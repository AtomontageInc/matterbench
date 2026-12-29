// Privilege is derived exclusively from the cookie session verified against
// Virtual Matter. Selection, preview and commit always use explicit release IDs.
import {check,hash,text,normalized} from "./kit.mjs";
import {positive,nonce,stamp} from "./store.mjs";
import {Publications} from "./publications.mjs";
import {sourceFiles,readSource,prepareEdition,persistEdition} from "./editions.mjs";

const stale="The selection changed. Review it again before saving.";
function plain(value,max) {
  const clean=text(value,max);
  check(!/[\p{C}\p{Zl}\p{Zp}]|[^\S ]/u.test(clean),"Use printable text on one line.");
  return clean;
}
function tags(list,limit=120) {
  check(Array.isArray(list) && list.length<=limit,"Use up to "+limit+" tags.");
  return [...new Set(list.map(s=>plain(s,96)))];
}
const delta=(before,after)=>Object.entries(after)
  .filter(([key,value])=>JSON.stringify(before[key])!==JSON.stringify(value))
  .map(([key,to])=>({key,from:before[key]??null,to}));
const describe=row=>({id:row.id,maker:row.maker,name:row.name,preview:row.preview});
const snapshot=(row,overlay)=>[row.id,row.sha256,row.rev,overlay?.seq,row.maker,row.name];
const result=row=>({seq:row.seq,action:row.action,count:row.count,at:row.at});
function idsOf(input) {
  const ids=input.ids;
  check(Array.isArray(ids) && ids.length && ids.length<=10000 &&
    ids.every(positive) && new Set(ids).size===ids.length,"Select distinct, published assets.");
  return ids;
}

export class Administration {
  constructor(service) {
    this.service=service;
    this.db=service.db;
    this.public=new Publications(service);
  }
  invalidate() {
    this.public=new Publications(this.service);
    this.service.lastPublicBundle=null;
  }
  // Also check at the transaction boundary after any asynchronous preparation.
  verify(digest) {
    const actor=this.db.signedIn(digest,false);
    check(actor,"Sign in with Virtual Matter first.",401);
    check(actor.role==="admin","Only a Virtual Matter admin can manage the Library.",403);
    return actor;
  }
  entries(catalog) {
    const all=new Map(this.public.catalog(catalog));
    for (const row of this.db.publications()) {
      all.set(row.id,{...row,preview:all.get(row.root)?.preview,
        tags:this.public.overlay.get(row.id)?.metadata.tags||[]});
    }
    return all;
  }
  dashboard(catalog) {
    const all=this.entries(catalog);
    const trash=[];
    for (const [id,row] of this.public.overlay) {
      if (!row.hidden || !all.has(id)) continue;
      trash.push({...describe(all.get(id)),actor:row.actor,at:row.at,batch:row.seq});
    }
    const recent=this.db.rows("SELECT seq,actor,at,action,count FROM library_action ORDER BY seq DESC LIMIT 25");
    return {trash:trash.sort((a,b)=>b.batch-a.batch),recent};
  }
  prepare(catalog,input) {
    const action=input.action, ids=idsOf(input);
    check(["delete","restore","tag","untag"].includes(action),"Unknown action.");
    const restore=action==="restore";
    const tag=action==="tag" || action==="untag" ? plain(input.tag,96) : null;
    const all=this.entries(catalog), overrides=this.public.overlay, hidden=this.db.hidden();
    const direct=new Set([...overrides].filter(([,r])=>r.hidden).map(([id])=>id));
    const after=new Set(direct), selection=new Set(ids);
    const changes=[], items=[], versions=[];
    for (const id of ids) {
      const row=all.get(id);
      check(row,"Choose published assets only.",404);
      check(restore ? direct.has(id) : !hidden.has(id),stale,409);
      const old=overrides.get(id);
      const metadata={...old?.metadata};
      const next={id,metadata,hidden:action==="delete",edition:old?.edition};
      const before={hidden:direct.has(id),tags:row.tags||[]};
      if (tag) {
        const exists=s=>s.toLowerCase()===tag.toLowerCase();
        metadata.tags=tags(action==="tag" ? (before.tags.some(exists) ? before.tags : [...before.tags,tag])
          : before.tags.filter(t=>!exists(t)));
        next.delta=delta(before,{tags:metadata.tags});
      } else {
        if (restore) after.delete(id); else after.add(id);
        next.delta=delta(before,{hidden:next.hidden});
      }
      versions.push(snapshot(row,old));
      if (next.delta.length) {
        items.push(describe(row));
        changes.push(next);
      }
    }
    check(changes.length,"None of the selected assets would change.");
    const affected=[], blocked=[];
    if (!tag) {
      // Only public descendants appear in this list. Drafts never appear in
      // any administrator response or public listing.
      for (const row of [...all.values()].filter(r=>r.parent).sort((a,b)=>a.id-b.id)) {
        if (after.has(row.parent)) after.add(row.id);
        if (!selection.has(row.id) && hidden.has(row.id)!==after.has(row.id)) affected.push(describe(row));
        if (selection.has(row.id) && after.has(row.id) && restore) blocked.push(row.id);
      }
    }
    const key=JSON.stringify([action,tag,versions,affected,blocked]);
    return {key,items,changes,affected,blocked};
  }
  log(actor,input,request,changes) {
    const db=this.db;
    const row=db.one("INSERT INTO library_action(uid,actor,at,action,count,nonce,request) VALUES(?,?,?,?,?,?,?) RETURNING seq,at,action,count",
      actor.uid,actor.handle,stamp(),input.action,changes.length,input.nonce,request);
    for (const item of changes) {
      const {id,delta,hidden,metadata,edition}=item;
      db.run("INSERT INTO library_event VALUES(?,?,?)",id,row.seq,JSON.stringify(delta));
      db.run("INSERT OR REPLACE INTO library_override VALUES(?,?,?,?,?)",id,Number(!!hidden),
        JSON.stringify(metadata),edition ? JSON.stringify(edition) : null,row.seq);
      if (item.files) persistEdition(db,id,row.seq,item);
    }
    return result(row);
  }
  replay(actor,input,request) {
    const old=this.db.one("SELECT seq,at,action,count,request FROM library_action WHERE uid=? AND nonce=?",
      actor.uid,nonce(input.nonce));
    if (!old) return null;
    check(old.request===request,"This operation ID was already used.",409);
    return result(old);
  }
  async batch(catalog,input,preview,digest,request) {
    const plan=this.prepare(catalog,input);
    const expected=await hash(plan.key);
    const actor=this.verify(digest);
    if (preview) return {expected,items:plan.items,affected:plan.affected,blocked:plan.blocked};
    const value=this.db.atomic(()=>{
      const retry=this.replay(actor,input,request);
      if (retry) return retry;
      check(input.expected===expected,stale,409);
      const current=this.prepare(catalog,input);
      check(current.key===plan.key,stale,409);
      return this.log(actor,input,request,current.changes);
    });
    this.invalidate();
    return value;
  }
  async route(path,url,input,digest) {
    const actor=this.verify(digest), db=this.db;
    if (input) db.throttle("manage/"+actor.uid,90,60);
    const catalog=await this.service.inventory();
    this.verify(digest);
    if (!input && path==="admin") return this.dashboard(catalog);
    if (input && path==="admin/preview") return this.batch(catalog,input,true,digest);
    let request;
    if (input) {
      check(input.confirm===true && typeof input.expected==="string","Review and confirm this change.");
      request=await hash(JSON.stringify([path,input]));
      const retry=this.replay(this.verify(digest),input,request);
      if (retry) return retry;
      if (path==="admin/batch") return this.batch(catalog,input,false,digest,request);
    }
    const match=/^admin\/([1-9]\d{0,14})(\/file)?$/.exec(path);
    check(match,"Unknown admin action.",404);
    const id=Number(match[1]);
    return this.item({catalog,id,digest,input,request,file:match[2] ? url.searchParams.get("path")||"" : null});
  }
  async item({catalog,id,digest,input,request,file}) {
    const db=this.db, actor=this.verify(digest), published=this.public;
    const base=catalog.get(id), current=db.resolve(id,base ? published.catalog(catalog) : catalog,null);
    const old=published.overlay.get(id);
    const key=row=>JSON.stringify(snapshot(row,this.public.overlay.get(id)));
    const version=key(current);
    const expected=await hash(version);
    const verify=()=>{
      const admin=this.verify(digest);
      check(version===key(db.resolve(id,base ? this.public.catalog(catalog) : catalog,null)),stale,409);
      return admin;
    };
    if (file!==null) {
      check(!input && base,"Choose a published source file.",404);
      const content=await readSource(this.service,base,file);
      verify();
      return {content,expected};
    }
    const before={name:current.name,description:current.description,tags:old?.metadata.tags||current.tags||[]};
    let kit;
    if (base) {
      const {brief,model,covers,cover}=await published.fields(base);
      Object.assign(before,{brief,model,cover,defaultVpm:current.defaultVpm});
      if (!input) {
        const files=await sourceFiles(this.service,base);
        verify();
        return {...describe(current),values:before,kind:base.kind,covers,files,expected};
      }
      if (Object.hasOwn(input.patch||{},"cover")) check(covers.some(c=>c.id===input.patch.cover),"Choose an existing preview.");
    } else {
      kit=await this.service.kit(catalog.get(current.root));
      before.settings=current.settings;
      if (!input) {
        verify();
        return {...describe(current),values:before,kind:"remix",allowed:kit.allowed,expected};
      }
    }
    check(input.expected===expected,stale,409);
    check(input.action==="edit" && input.patch && typeof input.patch==="object" && !Array.isArray(input.patch),
      "Choose fields to edit.");
    const patch={};
    for (const [k,v] of Object.entries(input.patch)) {
      check(Object.hasOwn(before,k),"This field cannot be changed.");
      if (k==="name") patch.name=plain(v,base?120:54);
      if (k==="description") patch.description=plain(v,base?1200:320);
      if (k==="tags") patch.tags=tags(v);
      if (k==="model") patch.model=plain(v,100);
      if (k==="brief") patch.brief=text(v,8000,true);
      if (k==="cover") patch.cover=v;
      if (k==="defaultVpm") {
        check(positive(v) && v<=100000,"Enter a whole number of voxels per metre.");
        patch.defaultVpm=v;
      }
      if (k==="settings") patch.settings=normalized(v,kit);
    }
    const diff=delta(before,patch);
    const change={id,metadata:{...old?.metadata},edition:old?.edition,delta:diff};
    const save=()=>this.log(this.verify(digest),input,request,[change]);
    let saved;
    if (!base) {
      check(!input.file,"Edit the remix settings.");
      if (patch.tags) change.metadata.tags=patch.tags;
      if (diff.some(d=>d.key!=="tags")) {
        verify();
        await db.save(actor,id,catalog,kit,{...before,...patch,publish:true,rev:current.rev,
          mode:current.mode,price:current.price},()=>{
            check(old?.seq===this.public.overlay.get(id)?.seq,stale,409);
            saved=save();
          });
      }
    } else {
      Object.assign(change.metadata,patch);
      if (input.file || diff.some(d=>d.key==="name" || d.key==="defaultVpm")) {
        const edition=await prepareEdition(this.service,base,current,{...before,...patch},input.file,actor);
        if (edition.source) diff.push(edition.source);
        Object.assign(change,edition);
      }
    }
    check(diff.length,"No changes to save.");
    if (!saved) saved=db.atomic(()=>{verify();return save();});
    this.invalidate();
    return saved;
  }
}
