import {check,Problem,hash,build,inspect} from "./kit.mjs";
import {published,approved,isSubmission,installs} from "./packages.mjs";
import {Administration} from "./administration.mjs";
import {Store,now,positive,firstRemix} from "./store.mjs";
import {identity,begin,poll,clearLogin,agentKey,random} from "./auth.mjs";
import {readGit} from "./read_git.mjs";
import {remixBundle} from "./bundle.mjs";
import {quote,finishPayment,resume,confirmPayment} from "./credits.mjs";

const domain="https://library.virtualmatter.ai";
function response(data,status,headers) {
  headers.set("Cache-Control","private, no-store");
  headers.set("X-Content-Type-Options","nosniff");
  headers.set("Cross-Origin-Resource-Policy","same-origin");
  headers.set("Referrer-Policy","no-referrer");
  headers.set("Content-Security-Policy","default-src 'none'; frame-ancestors 'none'");
  if (data instanceof Uint8Array) return new Response(data,{status,headers});
  return Response.json(data,{status,headers});
}
async function body(req,limit=16384) {
  check(req.headers.get("Content-Type")?.split(";")[0]==="application/json","Use JSON.",415);
  check(Number(req.headers.get("Content-Length"))<=limit,"Request too large.",413);
  const reader=req.body?.getReader();
  check(reader,"Missing fields.");
  const parts=[];
  let size=0;
  for (;;) {
    const {value,done}=await reader.read();
    if (done) break;
    size+=value.length;
    check(size<=limit,"Request too large.",413);
    parts.push(value);
  }
  let data;
  try {data=JSON.parse(await new Blob(parts).text());} catch {throw new Problem(400,"Invalid JSON.");}
  check(data && typeof data==="object" && !Array.isArray(data),"Use a JSON object.");
  return data;
}

export class LibraryCommunity {
  constructor(ctx,env) {
    this.db=new Store(ctx.storage);
    this.env=env;
    this.cleanAfter=0;
    this.catalog=null;
    this.lastPublicBundle=null;
    this.loginSalt=random();
    this.management=new Administration(this);
    // An empty or mismatched Durable Object must never expose an unfiltered
    // release. Restoring a listing leaves an explicit moderation decision.
    const expected=env.REQUIRED_PUBLICATION_IDS;
    this.policyReady=expected===undefined || (typeof expected==="string" &&
      expected.split(",").every(id=>/^[1-9][0-9]{0,8}$/.test(id) &&
        this.management.public.overlay.has(Number(id))));
  }
  async asset(path) {
    let r=await this.env.ASSETS.fetch(new Request(domain+"/api/v2/"+path));
    if (r.status===404) r=await this.env.ASSETS.fetch(new Request(domain+"/api/v1/"+path));
    check(r.status===200,"The published recipe is unavailable.",503);
    return r;
  }
  async inventory() {
    if (!this.catalog) {
      const index=await (await this.asset("catalog.json")).json();
      check(index.schema==="matterlibrary/v1" && index.count===index.recipes.length,"Catalog unavailable.",503);
      check(index.recipes.every(r=>positive(r.id) && r.id<firstRemix),"Invalid release ID.",503);
      this.catalog=new Map(index.recipes.map(r=>[r.id,r]));
    }
    return this.catalog;
  }
  async kit(base) {
    const r=await this.asset("recipes/"+base.id+".zip");
    const bytes=new Uint8Array(await r.arrayBuffer());
    check(bytes.length===base.bytes && await hash(bytes)===base.sha256,"Source changed. Try again later.",503);
    return inspect(bytes,base);
  }
  async gitDownload(item,base,catalog,actor) {
    // Serve both smart HTTP requests from one export. Only a public bundle
    // can enter this one-entry cache. Re-evaluate the *whole* visible lineage
    // on every access so a parent changing terms invalidates the response.
    const key=versions=>base.git.head+"/"+versions.map(v=>v.id+"."+v.rev).join("/");
    const versions=this.db.exportRevisions(item,base);
    const signature=key(versions);
    if (!actor && this.lastPublicBundle?.signature===signature) return this.lastPublicBundle.data;
    const kit=await this.kit(base);
    const data=await remixBundle(kit,base,versions,p=>this.asset(p));
    const current=this.db.resolve(item.id,catalog,actor);
    check(this.db.canDownload(current,actor) && key(this.db.exportRevisions(current,base))===signature,
      "A publication changed. Fetch this edition again.",409);
    if (!actor) this.lastPublicBundle={signature,data};
    return data;
  }
  async fetch(req) {
    const headers=new Headers();
    try {
      check(this.policyReady,"Publication history is unavailable.",503);
      if (!new URL(req.url).pathname.startsWith("/community/")) {
        const view=this.management.public;
        const out=await view.serve(req);
        check(view===this.management.public,"The Library changed. Refresh to try again.",409);
        return out;
      }
      return response(await this.route(req,headers),200,headers);
    } catch (err) {
      if (err instanceof Problem) return response({error:err.message},err.status,headers);
      // Do not surface platform replies, account IDs, authentication material or SQL.
      return response({error:"The Library couldn’t complete that request. Try again."},503,headers);
    }
  }
  async route(req,headers) {
    const url=new URL(req.url);
    const path=url.pathname.slice("/community/".length);
    const db=this.db;
    const post=req.method==="POST";
    check(url.pathname.startsWith("/community/") && (post||req.method==="GET"),"Unknown route.",404);
    const hasBearer=req.headers.has("Authorization");
    const credits=this.env.CREDIT_GRANTS==="enabled";
    const remixes=this.env.REMIXES==="enabled";
    if (now()>=this.cleanAfter) {db.cleanup();this.cleanAfter=now()+120;}
    const internal=path==="quote" && credits && post;
    if (post) {
      if (hasBearer || internal) {
        check(!req.headers.has("Cookie") && !req.headers.has("Origin"),"Use a dedicated client.",403);
      } else {
        check(req.headers.get("Origin")===domain &&
          (req.headers.get("Sec-Fetch-Site")||"same-origin")==="same-origin","Use MatterLibrary to make this change.",403);
      }
    }
    if (path==="admin" || path.startsWith("admin/")) {
      check(!hasBearer,"Agent keys cannot manage the Library.",403);
      const {digest}=await identity(db,req);
      this.management.verify(digest);
      return this.management.route(path,url,post ? await body(req,1024*1024) : null,digest);
    }
    const input=post ? await body(req) : null;
    if (internal) return quote(db,input.code);
    const {user}=await identity(db,req);
    const agent=user?.role==="agent";
    const actor=agent ? null : user;
    if (post && hasBearer) check(agent && /^items\/[1-9]\d*\/comment$/.test(path),"Agent keys only allow comments.",403);
    if (!post && path==="index") {
      const summary=db.summary(actor,actor ? await this.inventory() : null);
      for (const copy of [...summary.items,...summary.mine])
        copy.tags=this.management.public.overlay.get(copy.id)?.metadata.tags||[];
      if(this.env.PACKAGE_IMPORTS!=="enabled")return {...summary,credits,remixes};
      const releases=await published(this.env);
      const view=this.management.public;
      const packages=releases.filter(r=>!view.hidden.has(r.id));
      const all=[...view.catalog(await this.inventory()).values(),...packages];
      return {...summary,credits,remixes,packages,installs:installs(this.env,all,view.hidden)};
    }
    if (post && path==="login") {
      const bucket=await hash(this.loginSalt+(req.headers.get("CF-Connecting-IP")||"dev"));
      db.throttle("login/"+bucket,12,600);
      db.throttle("site-login",200,60);
      return begin(db,req,headers);
    }
    if (post && path==="poll") return poll(db,req,headers,(invoice,who,access)=>{
      check(credits && actor?.uid===who.uid,"Return to the same account to complete payment.",403);
      return finishPayment(db,who,invoice,access);
    });
    if (post && (path==="cancel" || path==="logout")) return clearLogin(db,req,headers,path==="logout");
    if (post) {
      check(user,"Sign in with Virtual Matter first.",401);
      db.throttle("write/"+user.uid,90,60);
      if (path==="agents" && actor) {
        check(typeof input.create==="boolean","Choose whether to issue or revoke a key.");
        return agentKey(db,actor,input.create);
      }
      if (path==="receipts" && actor && credits) return resume(db,actor);
    }
    const match=/^items\/([1-9]\d{0,14})(?:\/(source|git|rate|comment|remove|fork|save))?$/.exec(path);
    check(match,"Unknown route.",404);
    const id=Number(match[1]), action=match[2];
    const original=await this.inventory();
    // Remixes remain pinned to the exact release their maker used.
    let catalog=original.has(id) ? this.management.public.catalog(original) : original;
    if(isSubmission(id)) {
      const row=await approved(this.env,id);
      check(row,"Package unavailable.",404);
      catalog=new Map([[id,row]]);
    }
    const item=db.resolve(id,catalog,actor);
    const base=catalog.get(item.root);
    if (!post && !action) {
      const cursor=Number(url.searchParams.get("before")||0);
      check(cursor===0 || positive(cursor),"Invalid cursor.");
      const kit=actor && item.owner===actor.uid ? await this.kit(base) : null;
      const current=db.resolve(id,catalog,actor);
      return {...db.detail(current,actor,kit,cursor,catalog),credits,remixes,
        edits:current.owner ? [] : this.management.public.changes(id,20)};
    }
    if (!post && (action==="source" || action==="git")) {
      check(item.owner && db.canDownload(item,actor),"Remix this edition to access its recipe.",403);
      const data=action==="git" ? await this.gitDownload(item,base,catalog,actor) :
        await build(await this.kit(base),db.credited(item,base),base);
      check(item.rev===db.resolve(id,catalog,actor).rev,"Edition changed.",409);
      const git=action==="git";
      headers.set("Content-Type",git ? "application/octet-stream" : "application/zip");
      headers.set("Content-Disposition","attachment; filename=matterlibrary-"+id+"-v"+item.rev+(git ? ".bundle" : ".zip"));
      headers.set("X-MatterLibrary-SHA256",await hash(data));
      return data;
    }
    check(post,"Unknown route.",404);
    if (["rate","comment","remove"].includes(action)) {
      check(item.published,"This draft is private.",403);
      if (action==="rate") db.rate(id,user,input.rating);
      if (action==="remove") db.remove(id,user,input.comment);
      const posted=action==="comment" ? db.comment(id,user,input) : null;
      return {feedback:db.feedback(id,actor),posted};
    }
    if (action==="fork") {
      check(remixes,"Account remixes are not open yet.",403);
      check(!this.management.public.overlay.get(id)?.edition,"Remix the revised source via Git.",409);
      check(base.kind!=="native","Account remixes for native kits are unavailable.",403);
      const result=db.fork(actor,id,catalog,await this.kit(base),input,credits ? random() : "");
      if (result.invoice) return confirmPayment(db,req,headers,actor,result.invoice);
      return result;
    }
    if (action==="save") {
      check(remixes,"Account remixes are not open yet.",403);
      check(credits || !["tip","required"].includes(input.mode),"Credit transfers are unavailable.",403);
      check(item.owner===actor.uid,"Only the maker can edit this asset.",403);
      return {copy:await db.save(actor,id,catalog,await this.kit(base),input)};
    }
    throw new Problem(404,"Unknown route.");
  }
}

export default {
  async fetch(req,env) {
    const uri=new URL(req.url);
    if (uri.origin!==domain) return response({error:"Use the Library host."},403,new Headers());
    // Worker-first routing. Only unrelated, exact static URLs can bypass
    // the same publication policy used for the API, gallery and downloads.
    if (/^\/(?:index\.html|(?:activity|studies)\/?|(?:factory|community|admin)\.(?:css|js)|site-header\.css|(?:mark|bench-mark)\.svg|public-sans\.woff2|OFL\.txt|api(?:\/(?:index\.html|guide\.(?:css|js)|v[12]\/matterlibrary\.py))?)?$/.test(uri.pathname))
      return env.ASSETS.fetch(req);
    const stub=env.COMMUNITY.get(env.COMMUNITY.idFromName("library-v1"));
    if (uri.pathname.startsWith("/git/")) return readGit(req,{ASSETS:stub,COMMUNITY:env.COMMUNITY,REMIXES:env.REMIXES},uri);
    return stub.fetch(req);
  }
};
