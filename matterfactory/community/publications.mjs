// The immutable release is the starting point for every projection. Never
// change it in place. A write discards the entire view, including media access.
import {isSubmission,published,approved,publishedResponse} from "./packages.mjs";
import {check} from "./kit.mjs";
import {downloadEdition,studioDownload} from "./editions.mjs";
const site="https://library.virtualmatter.ai";
const view=key=>site+"/views/"+key+".webp";
const javascript=(name,data)=>"const "+name+" = "+JSON.stringify(data).replace(/</g,"\\u003c")+";\n";
const keyPattern=/^[0-9a-f]{24}$/;
const missing=()=>new Response("This asset is unavailable.\n",{status:404,headers:{
  "Content-Type":"text/plain; charset=utf-8","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"
}});
function dynamic(req,bytes,type,attachment=false) {
  const headers=new Headers({
    "Cache-Control":"no-store","Content-Type":type,"X-Content-Type-Options":"nosniff",
    "Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'",
    "Referrer-Policy":"no-referrer"
  });
  if (type.startsWith("text/javascript")) headers.set("Cross-Origin-Resource-Policy","same-origin");
  else headers.set("Access-Control-Allow-Origin","*");
  if (attachment) headers.set("Content-Disposition","attachment");
  return new Response(req.method==="HEAD" ? null : bytes,{headers});
}
function rawScript(raw,name) {
  const prefix="const "+name+" = ";
  check(raw.startsWith(prefix) && raw.endsWith(";"),"Missing publication data.",503);
  return JSON.parse(raw.slice(prefix.length,-1));
}
function coversFor(log,event) {
  const photos=event.pictures||log.designs[event.design].pictures;
  const keys=new Map();
  for (const [k,v] of Object.entries(photos)) if (keyPattern.test(v)) keys.set(v,k==="small" ? "Original thumbnail" : k);
  for (const v of (event.study||event.native)?.views||[]) {
    if (v.kind!=="motion" && keyPattern.test(v.key)) keys.set(v.key,v.caption);
  }
  return [...keys].map(([id,label])=>({id,label,url:view(id)}));
}
export class Publications {
  constructor(service) {
    this.service=service;
    this.db=service.db;
    this.overlay=new Map(this.db.rows("SELECT o.*,a.actor,a.at FROM library_override o JOIN library_action a USING(seq)")
      .map(row=>[row.asset,{...row,metadata:JSON.parse(row.metadata),edition:JSON.parse(row.edition)}]));
    this.hidden=this.db.hidden();
    this.cache=new Map();
  }
  catalog(original) {
    if (!this.overlay.size) return original;
    if (!this.items) {
      this.items=new Map(original);
      for (const [id,{metadata,edition}] of this.overlay) {
        const base=original.get(id);
        if (!base) continue;
        check(!edition || edition.base===base.sha256,"The edited edition needs its source release.",503);
        const {cover,...patch}=metadata;
        const row={...base,...patch,...edition?.record};
        // A release inventory is pinned to one exact source archive and Git head.
        if (edition) delete row.inventory;
        if (cover) row.preview=view(cover);
        this.items.set(id,row);
      }
    }
    return this.items;
  }
  changes(id,limit=100) {
    return this.db.rows("SELECT actor,at,action,delta FROM library_event JOIN library_action USING(seq) "+
      "WHERE asset=? AND action IN ('tag','untag','edit') ORDER BY seq DESC LIMIT ?",id,limit)
      .map(r=>({...r,delta:JSON.parse(r.delta)}));
  }
  async script(name,file) {
    const r=await this.service.env.ASSETS.fetch(new Request(site+"/"+file));
    check(r.ok,"Missing publication data.",503);
    return rawScript((await r.text()).trim(),name);
  }
  async source() {
    if (!this.service.records) {
      const log=await this.script("FactoryLog","records.js");
      this.service.records={log,byID:new Map(log.events.map(e=>[e.id,e]))};
    }
    return this.service.records;
  }
  async fields(base) {
    const {log,byID}=await this.source();
    const event=byID.get(base.id), original=byID.get(event.origin);
    const metadata=this.overlay.get(base.id)?.metadata;
    const covers=coversFor(log,event);
    return {covers,cover:metadata?.cover||covers[0].id,
      brief:metadata?.brief??log.briefs[original.shared]??original.brief??"",
      model:metadata?.model??original.model??""};
  }
  async project(catalog) {
    if (this.projected) return this.projected;
    const {log}=await this.source(), pub=await this.script("Publications","publications.js");
    const gone=new Set(), blocked=new Set();
    for (const [origin,entry] of Object.entries(pub)) {
      if (this.hidden.has(entry.id)) {
        gone.add(Number(origin));
        delete pub[origin];
        continue;
      }
      const item=catalog.get(entry.id);
      if (this.overlay.has(entry.id) && item) Object.assign(entry,{title:item.name,sha256:item.sha256,
        edits:[...this.changes(entry.id,20).map(({actor,at,delta})=>({actor,at,fields:delta.map(d=>d.key)})),...(entry.edits||[])]});
    }
    const current=log.current.filter(id=>!this.hidden.has(id));
    const events=[], designs={}, shared=new Set();
    for (const original of log.events) {
      if (gone.has(original.origin)) {blocked.add(original.id);continue;}
      const e={...original}, item=catalog.get(e.id), row=this.overlay.get(e.id);
      designs[e.design]=log.designs[e.design];
      if (e.shared!=null) shared.add(e.shared);
      if (e.native?.related) e.native={...e.native,related:e.native.related.filter(id=>!this.hidden.has(id))};
      if (item && row) {
        // Historical events may share a design. Preserve their original names.
        e.listing={...row.metadata,sourceChanged:!!row.edition?.sourceChanged};
        if (e.native) e.native={...e.native,sha256:item.sha256,bytes:item.bytes};
      }
      events.push(e);
    }
    const briefs=log.briefs.map((s,i)=>shared.has(i) ? s : "");
    const data={...log,current,events,designs,briefs};
    const script=javascript("FactoryLog",data);
    const media=new Set([...script.matchAll(/"([a-f0-9]{24})"/g)].map(m=>m[1]));
    this.projected={blocked,media,records:script,publications:javascript("Publications",pub)};
    return this.projected;
  }
  async index(version,catalog) {
    if (!this.cache.has(version)) {
      const r=await this.service.env.ASSETS.fetch(new Request(site+"/api/"+version+"/catalog.json"));
      check(r.ok,"Missing release.",503);
      const data=await r.json();
      data.recipes=data.recipes.filter(i=>!this.hidden.has(i.id)).map(i=>this.overlay.has(i.id) ? catalog.get(i.id) : i);
      data.count=data.recipes.length;
      this.cache.set(version,JSON.stringify(data));
    }
    return this.cache.get(version);
  }
  async guide(req,catalog,textOnly) {
    const live=[...catalog.values()].filter(r=>!this.hidden.has(r.id));
    const example=live.find(r=>r.alias==="palm")||live[0];
    const url=site+(textOnly?"/llms.txt":"/api/");
    const r=await this.service.env.ASSETS.fetch(new Request(url));
    check(r.ok,"Missing download guide.",503);
    const headers=new Headers(r.headers);
    for(const key of ["Content-Encoding","Content-Length","ETag","Last-Modified","Content-Range"]) headers.delete(key);
    headers.set("Cache-Control","no-store");
    let page=await r.text();
    if (textOnly) {
      page=page.replace(/ For example https:\/\/library\.virtualmatter\.ai\/api\/(v[12])\/recipes\/\d+\.zip/,
        (_,v)=>example ? " For example "+site+"/api/"+v+"/"+example.archive : "");
    } else if (example) {
      const match=/<a class="example" href="\/props\/(\d+)">/.exec(page);
      check(match,"Unknown download guide.",503);
      const old=(await this.service.inventory()).get(Number(match[1]));
      const escape=s=>s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
      page=page.replace(/Search \d+ props /,"Search "+live.length+(live.length===1?" prop ":" props "))
        .replaceAll("--maker virtualmatter "+(old.alias||old.id),"--maker "+example.maker+" "+(example.alias||example.id))
        .replaceAll("search "+(old.alias||old.id),"search "+(example.alias||example.id))
        .replaceAll(new RegExp("\\b"+old.id+"\\b","g"),String(example.id))
        .replace(/<a class="example" [\s\S]*?<\/a>/,()=>'<a class="example" href="/props/'+example.id+
          '"><img src="'+example.preview.slice(site.length)+'" alt=""><span>'+escape(example.name)+
          ' <small>#'+example.id+'</small></span></a>');
    } else {
      page=page.replace(/<main[\s\S]*?<\/main>/,
        '<main id="guide" class="wrap"><h1>Recipe downloads</h1><p>No public recipes are currently available.</p></main>');
    }
    return new Response(req.method==="HEAD" ? null : page,{headers});
  }
  async serve(req) {
    const path=new URL(req.url).pathname;
    const pass=()=>this.service.env.ASSETS.fetch(req);
    if (!["GET","HEAD","OPTIONS"].includes(req.method)) return missing();
    const archive=/^\/api\/v[12]\/(?:recipes\/([1-9]\d*)\.zip|git\/([1-9]\d*)\.bundle|history\/([1-9]\d*)\.json)$/.exec(path);
    const git=/^\/git\/([1-9]\d*)\.git\/(?:HEAD|info\/refs|objects\/(?:info\/packs|pack\/pack-[a-f0-9]{40}\.(?:pack|idx)|[a-f0-9]{2}\/[a-f0-9]{38}))$/.exec(path);
    const inventory=/^\/api\/v[12]\/inventory\/([1-9]\d*)\.json$/.exec(path);
    const list=/^\/api\/(v[12])\/catalog\.json$/.exec(path);
    const prop=/^\/props\/([1-9]\d*)(?:\/[\w-]+)?\/?$/.exec(path);
    const media=/^\/(?:views\/([a-f0-9]{24})\.webp|motion\/([a-f0-9]{24})\.mp4)$/.exec(path);
    const guide=path==="/api/" || path==="/llms.txt";
    const records=path==="/records.js", publications=path==="/publications.js";
    if (!(archive||inventory||git||list||prop||media||records||publications||guide)) return missing();
    const id=Number(inventory?.[1]||archive?.[1]||archive?.[2]||archive?.[3]||git?.[1]||prop?.[1]);
    if (this.hidden.has(id)) return missing();
    const env=this.service.env;
    if(list?.[1]==="v2" && env.PACKAGE_IMPORTS==="enabled") {
      const projection=this.catalog(await this.service.inventory());
      const data=JSON.parse(await this.index("v2",projection));
      for(const row of await published(env))if(!this.hidden.has(row.id))data.recipes.push(row);
      data.count=data.recipes.length;
      return dynamic(req,JSON.stringify(data),"application/json");
    }
    const preview=media?.[1] && /^15[0-9]{8}/.test(media[1]) ? Number(media[1].slice(0,10)) : null;
    if(preview && env.PACKAGE_IMPORTS==="enabled"){
      const row=await approved(env,preview);
      if(row?.preview===site+path){
        if(this.hidden.has(preview))return missing();
        const body=await publishedResponse(env,preview,"preview");
        return body ? dynamic(req,body,"image/webp") : missing();
      }
      return missing();
    }
    if(isSubmission(id)){
      if(prop) {
        if(!await approved(env,id))return missing();
        return env.ASSETS.fetch(new Request(site+"/"));
      }
      const kind=inventory?"inventory":archive?.[1]?"archive":archive?.[2]?"bundle":archive?.[3]?"history":"";
      if(!kind)return missing();
      const body=await publishedResponse(env,id,kind);
      if(!body)return missing();
      const mime=kind==="archive"?"application/zip":kind==="bundle"?"application/octet-stream":"application/json";
      return dynamic(req,body,mime,kind==="bundle"||kind==="archive");
    }
    const change=this.overlay.get(id);
    if (inventory) {
      if (change?.edition) return missing();
      const row=(await this.service.inventory()).get(id);
      if (row?.inventory?.file!=="inventory/"+id+".json") return missing();
      return pass();
    }
    if (archive?.[1] && req.method!=="OPTIONS" && new URL(req.url).searchParams.get("studio")==="1") {
      const row=this.catalog(await this.service.inventory()).get(id);
      if (!row) return missing();
      if (row.kind!=="native") {
        const bytes=await studioDownload(this.service,row,!!change?.edition);
        return dynamic(req,bytes,"application/zip",true);
      }
    }
    // Smart HTTP serves the current bundle. Never fall back to stale loose objects.
    if (git && change?.edition) return missing();
    if (req.method==="OPTIONS" || !this.overlay.size || git || (archive && !change)) return pass();
    if ((media||prop) && !this.hidden.size) return pass();
    const catalog=this.catalog(await this.service.inventory());
    if (guide) return this.guide(req,catalog,path==="/llms.txt");
    if (list) return dynamic(req,await this.index(list[1],catalog),"application/json");
    if (archive) {
      const row=catalog.get(id);
      if (!row) return missing();
      if (archive[3]) {
        const doc=await (await this.service.asset(row.history)).json();
        Object.assign(doc,{git:row.git,sha256:row.sha256,edits:[...(doc.edits||[]),...this.changes(id,-1).reverse()]});
        return dynamic(req,JSON.stringify(doc),"application/json");
      }
      if (!change.edition) return pass();
      const bytes=await downloadEdition(this.service,row,!!archive[2]);
      return dynamic(req,bytes,archive[2] ? "application/octet-stream" : "application/zip",true);
    }
    const projected=await this.project(catalog);
    if (media) return projected.media.has(media[1]||media[2]) ? pass() : missing();
    if (prop) return projected.blocked.has(id) ? missing() : pass();
    return dynamic(req,records ? projected.records : projected.publications,"text/javascript; charset=utf-8");
  }
}
