// Isolated SQLite and stubbed Virtual Matter responses. Never log in to a live account.
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {test} from "node:test";
import {execFileSync} from "node:child_process";
import {mkdtempSync,readFileSync,rmSync,writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {strToU8,strFromU8,zipSync,unzipSync} from "fflate";
import {Store,now,stamp} from "./store.mjs";
import worker,{LibraryCommunity} from "./index.mjs";
import {hash,inspect,build} from "./kit.mjs";
import {random} from "./auth.mjs";
import {quote,finishPayment,resume} from "./credits.mjs";

const origin="https://library.virtualmatter.ai";
const alice={uid:"af225723-3099-4c12-9073-6dd67b57d011",handle:"alice",role:"maker"};
const bob={uid:"af225723-3099-4c12-9073-6dd67b57d022",handle:"bob",role:"maker"};
const root={id:80001,name:"Tower",description:"A stone tower.",maker:"virtualmatter",publisher:"virtualmatter",entry:"Tower.lua",publishedAt:stamp(),sourceAt:stamp()};
const metadata={id:root.id,kind:"study",name:root.name,entry:root.entry,settings:{towers:3,tint:"00ffee"},allowed:{towers:{type:"integer",min:1,max:4},tint:{type:"hex6"}}};
const archive=zipSync({"recipe.json":strToU8(JSON.stringify(metadata)),"README.md":strToU8("Setup"),
   "Tower.lua":strToU8("local EDITION={\n    towers=3,\n    tint=\"00ffee\",\n}\nreturn EDITION\n")});
root.bytes=archive.length;
root.sha256=await hash(archive);
const kit=inspect(archive,root), catalog=new Map([[root.id,root]]);
const fork=(rev,amount=0)=>({rev,amount,confirm:true,nonce:random()});
const edit=(rev,opts={})=>({rev,publish:true,name:"Green tower",description:"My new tower",mode:"free",price:0,settings:{towers:4,tint:"d7ffaa"},...opts});

function storage() {
  const db=new DatabaseSync(":memory:");
  return {
    transactionSync(fn) {
      db.exec("BEGIN");
      try {const result=fn(); db.exec("COMMIT"); return result;}
      catch(err) {db.exec("ROLLBACK"); throw err;}
    },
    sql:{exec(sql,...values){
      if (sql.includes("CREATE TABLE")) {db.exec(sql);return;}
      const rows=db.prepare(sql).all(...values);
      return {toArray:()=>rows};
    }}
  };
}

async function setup({remixes=true,credits=false}={}) {
  const svc=new LibraryCommunity({storage:storage()},{
    REMIXES:remixes?"enabled":"off",CREDIT_GRANTS:credits?"enabled":"off",
    ASSETS:{fetch:async r=>r.url.endsWith("/catalog.json") ?
      Response.json({schema:"matterlibrary/v1",count:1,recipes:[root]}) :
      new Response(archive)}});
  const headers={};
  for (const user of [alice,bob]) {
    const key=random();
    svc.db.signIn(await hash(key),user.uid,user.handle,user.role,3600);
    headers[user.handle]={Cookie:"__Host-ml-session="+key,Origin:origin};
  }
  async function call(who,path,body,status=200) {
    const opts={headers:{"Content-Type":"application/json",...(typeof who==="string"?headers[who]:who)}};
    if (body!==undefined) Object.assign(opts,{method:"POST",body:JSON.stringify(body)});
    const r=await svc.fetch(new Request(origin+"/community/"+path,opts));
    assert.equal(r.status,status,path+" "+r.status+" (expected "+status+")");
    assert.equal(r.headers.get("Cache-Control"),"private, no-store");
    if (r.headers.get("Content-Type")==="application/zip") return new Uint8Array(await r.arrayBuffer());
    const data=await r.json();
    assert(!JSON.stringify(data).includes(alice.uid) && !JSON.stringify(data).includes(bob.uid));
    return data;
  }
  return {svc,call,headers};
}

test("single maker vote distinguishes zero from clear, blocks cross-origin and invalid writes",async()=>{
  const {call,headers}=await setup();
  const path="items/80001/rate";
  await call({},path,{rating:3},403);
  await call({Origin:origin},path,{rating:3},401);
  await call({...headers.alice,Origin:"https://another.invalid"},path,{rating:4},403);
  for (const n of [-1,6,"5",1.3,false,undefined]) await call("alice",path,{rating:n},400);
  const a=await call("alice",path,{rating:0,handle:"bob"});
  assert.equal(a.feedback.yours,0);
  assert.equal(a.feedback.count,1);
  assert.equal((await call("bob",path,{rating:5})).feedback.total,5);
  assert.equal((await call("alice",path,{rating:2})).feedback.total,7);
  const cleared=await call("alice",path,{rating:null});
  assert.equal(cleared.feedback.count,1);
  assert.equal(cleared.feedback.yours,null);
  assert.equal((await call({},"index")).counts[80001].total,5);
});

test("agent keys only post, retry once, revoke and respect author ownership",async()=>{
  const {call}=await setup();
  const base="items/80001/";
  const key=await call("alice","agents",{create:true});
  const agent={Authorization:"Bearer "+key.token};
  const text={text:"The gate sticks.",kind:"problem",nonce:random(),handle:"bob",agent:false};
  const send=await call(agent,base+"comment",text);
  assert.equal(send.feedback.messages[0].handle,"alice");
  assert.equal(send.feedback.messages[0].agent,true);
  assert.equal((await call(agent,base+"comment",text)).posted,send.posted);
  await call(agent,base+"comment",{...text,text:"changed"},409);
  for (const route of ["agents",base+"rate",base+"remove",base+"fork",base+"save","logout"])
    await call(agent,route,text,403);
  await call("bob",base+"remove",{comment:send.posted},403);
  await call("alice",base+"remove",{comment:send.posted});
  await call("alice","agents",{create:false});
  await call(agent,base+"comment",text,401);
  assert.equal((await call({},"items/80001")).feedback.comments,0);
});

test("immutable parent editions, owner-only drafts, public diffs and typed source changes",async()=>{
  const {call}=await setup();
  const params=fork(0);
  const first=(await call("alice","items/80001/fork",params)).copy;
  const path="items/"+first.id;
  assert.equal((await call("alice","items/80001/fork",params)).copy.id,first.id);
  await call("bob",path,undefined,404);
  await call("alice",path+"/save",edit(1,{publish:false,name:"Private draft"}));
  await call("alice",path+"/save",edit(1),409);
  await call("alice",path+"/save",edit(2,{settings:{...metadata.settings,tint:"0 + f()"}}),400);
  await call("alice",path+"/save",edit(2,{mode:"required",price:2}),403);
  await call("alice",path+"/save",edit(2));
  assert.equal((await call("alice",path)).tree.length,3);
  const view=await call("bob",path);
  assert.equal(view.tree.length,2);
  assert(!JSON.stringify(view).includes("Private draft"));
  assert.equal(view.item.parentName,root.name);
  assert.equal(view.tree[1].delta.find(x=>x.key==="settings.towers").before,3);
  await call("bob",path+"/save",edit(3),403);
  const child=(await call("bob",path+"/fork",fork(3))).copy;
  await call("alice",path+"/save",edit(3,{mode:"closed",name:"Now closed"}));
  await call("bob",path+"/source",undefined,403);
  await call("bob",path+"/git",undefined,403);
  await call("bob",path+"/fork",fork(4),403);
  const source=await call("bob","items/"+child.id+"/source");
  const files=unzipSync(source);
  const attribution=JSON.parse(strFromU8(files["Remix.json"]));
  assert.equal(attribution.parentName,"Green tower");
  assert.equal(attribution.parentRevision,3);
  assert.match(strFromU8(files["Tower.lua"]),/towers=4,/);
  assert.equal((await call({},"index")).items.length,1);
});

test("feature switches fail closed and denied payments never issue a copy",async()=>{
  const {call}=await setup({remixes:false});
  await call("alice","items/80001/fork",fork(0),403);
  const db=new Store(storage());
  const first=db.fork(alice,root.id,catalog,kit,fork(0)).copy;
  await db.save(alice,first.id,catalog,kit,edit(1,{mode:"required",price:8}));
  assert.throws(()=>db.fork(bob,first.id,catalog,kit,fork(2,8)),/unavailable/);
  assert.throws(()=>db.fork(bob,first.id,catalog,kit,fork(2,7),random()),/minimum/);
  assert.equal(db.summary(bob).mine.length,0);
  const detail=db.detail(db.resolve(first.id,catalog,bob),bob,null,0,catalog);
  assert.equal(detail.downloadable,false);
  assert(detail.tree[1].delta.every(d=>d.hidden && !Object.hasOwn(d,"after")));
  assert(!JSON.stringify(detail).includes("d7ffaa"));
});

test("optional tips, required price inheritance, receipt verification and lost replies",async t=>{
  const db=new Store(storage());
  const first=db.fork(alice,root.id,catalog,kit,fork(0)).copy;
  await db.save(alice,first.id,catalog,kit,edit(1,{mode:"tip",price:10}));
  assert.equal(db.fork(bob,first.id,catalog,kit,fork(2)).copy.floor,0);
  const optional=db.fork(bob,first.id,catalog,kit,fork(2,3),random());
  assert.equal(quote(db,optional.invoice).fee,0);
  await db.save(alice,first.id,catalog,kit,edit(2,{mode:"required",price:20}));
  const request=fork(3,25);
  const {invoice}=db.fork(bob,first.id,catalog,kit,request,random());
  assert.equal(db.fork(bob,first.id,catalog,kit,request,random()).invoice,invoice);
  const q=quote(db,invoice);
  assert.equal(q.seller,alice.uid);
  assert.equal(q.buyer,bob.uid);
  assert.equal(q.amount,25);
  assert.equal(q.fee,20);
  assert.throws(()=>quote(db,random()),/expired/);
  const receipt={granted:true,source:q.source,version:q.version,amount:q.amount};
  let debits=0;
  t.mock.method(globalThis,"fetch",async(url,params)=>{
    const payload=JSON.parse(params.body);
    assert.equal(params.redirect,"manual");
    if (url.endsWith("/purchase")) {
      assert.equal(params.headers.Authorization,"Bearer approval");
      if (payload.code===optional.invoice) return new Response(null,{status:402});
      debits++;
      throw new Error("reply lost");
    }
    assert.equal(params.headers.Authorization,undefined);
    assert(url.endsWith("/receipt"));
    if(payload.code===optional.invoice) return new Response(null,{status:404});
    return Response.json(receipt);
  });
  await assert.rejects(finishPayment(db,alice,invoice,"approval"),/same account/);
  await assert.rejects(finishPayment(db,bob,optional.invoice,"approval"),/Not enough/);
  await assert.rejects(finishPayment(db,bob,invoice,"approval"),/unknown/);
  assert.equal(db.summary(bob).mine.length,1);
  await Promise.all([resume(db,bob),resume(db,bob)]);
  const result=await finishPayment(db,bob,invoice,"approval");
  assert.equal(debits,1);
  assert.equal(db.summary(bob).mine.length,2);
  assert.equal(db.fork(bob,first.id,catalog,kit,request,random()).copy.id,result.copy.id);
  const purchase=db.resolve(result.copy.id,catalog,bob);
  assert.equal(purchase.floor,20);
  await assert.rejects(db.save(bob,purchase.id,catalog,kit,edit(1)),/inherits/);
  await db.save(bob,purchase.id,catalog,kit,edit(1,{mode:"required",price:20}));
  assert.throws(()=>quote(db,invoice),/expired/);
});

test("secure device session, interval, logout and account status",async t=>{
  const {svc,call}=await setup();
  const local={Origin:origin,"Content-Type":"application/json"};
  let refused=true, admin=false, handle=alice.handle;
  const oidc=t.mock.method(globalThis,"fetch",async(url,options)=>{
    if(url.endsWith("/auth/device")) return Response.json({verification_uri:"https://auth.atomontage.app/auth/realms/Atomontage/device",device_code:random(),user_code:"ABC-XYZ",expires_in:600});
    if(url.endsWith("/token")) return Response.json({access_token:"private",refresh_token:"never-send",expires_in:280});
    assert(url.endsWith("/me"));
    assert.equal(options.headers.Authorization,"Bearer private");
    return Response.json({...alice,id:alice.uid,age_confirmed:true,age_refused:false,disabled:refused,handle,is_admin:admin,is_partner:true,provisioning_status:"active"});
  });
  const challenge=async()=>{
    const r=await svc.fetch(new Request(origin+"/community/login",{method:"POST",headers:local,body:"{}"}));
    const data=await r.json();
    assert.equal(data.code,"ABC-XYZ");
    assert.equal(data.device_code,undefined);
    const auth={...local,Cookie:r.headers.get("set-cookie").split(";")[0]};
    const n=oidc.mock.callCount();
    assert((await call(auth,"poll",{})).wait>0);
    assert.equal(oidc.mock.callCount(),n);
    svc.db.run("UPDATE pending SET next=?",now()-1);
    return auth;
  };
  await call(await challenge(),"poll",{},403);
  refused=false;
  const auth=await challenge();
  const response=await svc.fetch(new Request(origin+"/community/poll",{method:"POST",headers:auth,body:"{}"}));
  const cookie=response.headers.getSetCookie().find(s=>s.startsWith("__Host-ml-session="));
  assert.match(cookie,/HttpOnly; Secure; SameSite=Strict; Path=\//);
  assert(!/private|never-send/.test(await response.text()));
  await call(auth,"poll",{},401);
  const maker={...local,Cookie:cookie.split(";")[0]};
  assert.equal((await call(maker,"index")).account.handle,alice.handle);
  await call(maker,"logout",{});
  assert.equal((await call(maker,"index")).account,null);
  admin="true";
  assert.equal((await call(await challenge(),"poll",{is_admin:true})).account.role,"maker");
  admin=true;
  handle="virtualmatter";
  const accepted=await call(await challenge(),"poll",{});
  assert.equal(accepted.account.role,"admin");
  assert(accepted.account.expires<=now()+280);
  admin=false;
  await call(await challenge(),"poll",{},403);
});

test("opening an edition never discloses a previous paid or closed setting",async()=>{
  for (const [mode,price] of [["required",8],["closed",0]]) {
    const db=new Store(storage());
    const copy=db.fork(alice,root.id,catalog,kit,fork(0)).copy;
    const secret={towers:2,tint:"cdef99"};
    await db.save(alice,copy.id,catalog,kit,edit(1,{mode,price,settings:secret}));
    await db.save(alice,copy.id,catalog,kit,edit(2));
    await db.save(alice,copy.id,catalog,kit,edit(3,{settings:{towers:3,tint:"1100ff"}}));
    const tree=db.lineage(root.id,null);
    assert(!JSON.stringify(tree).includes(secret.tint));
    assert(tree[2].delta.every(d=>d.hidden && !Object.hasOwn(d,"before")));
    assert.equal(tree[3].delta.find(d=>d.key==="settings.tint").before,"d7ffaa");
    const mine=db.lineage(root.id,alice);
    assert.equal(mine[2].delta.find(d=>d.key==="settings.tint").before,secret.tint);
    const history=db.exportRevisions(db.resolve(copy.id,catalog,bob),root);
    assert.deepEqual(history.map(r=>r.rev),[3,4]);
    assert(!JSON.stringify(history).includes(secret.tint));
  }
});

test("maker sees the last draft change and visitors see only the published change",async()=>{
  const db=new Store(storage());
  const copy=db.fork(alice,root.id,catalog,kit,fork(0)).copy;
  await db.save(alice,copy.id,catalog,kit,edit(1,{publish:false,settings:{towers:2,tint:"88f0aa"}}));
  await db.save(alice,copy.id,catalog,kit,edit(2));
  const owner=db.lineage(root.id,alice).at(-1).delta;
  assert.equal(owner.find(d=>d.key==="settings.towers").before,2);
  const visitors=db.lineage(root.id,null);
  assert(!JSON.stringify(visitors).includes("88f0aa"));
  assert.equal(visitors.at(-1).delta.find(d=>d.key==="settings.towers").before,3);
});

test("edition 65 retains the first released parent and all public changes",async()=>{
  const db=new Store(storage());
  const copy=db.fork(alice,root.id,catalog,kit,fork(0)).copy;
  await db.save(alice,copy.id,catalog,kit,edit(1,{name:"Unpublished work",publish:false}));
  for(let n=2;n<=70;n++) await db.save(alice,copy.id,catalog,kit,edit(n,{name:"Public tower "+n}));
  const child=db.fork(bob,copy.id,catalog,kit,fork(71)).copy;
  await db.save(bob,child.id,catalog,kit,edit(1));
  const revisions=db.exportRevisions(db.resolve(child.id,catalog,null),root);
  assert.equal(revisions.length,70);
  assert.equal(revisions[0].name,"Public tower 2");
  assert.equal(revisions.at(-1).parentRev,71);
  assert.equal(revisions.at(-1).parentMaker,"alice");
  assert(!JSON.stringify(revisions).includes("Unpublished work"));
});

test("real Git fetch preserves earlier commits, excludes drafts and rechecks access on cached bundles",async t=>{
  const dir=mkdtempSync(join(tmpdir(),"library-history-"));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const env={PATH:process.env.PATH,HOME:dir,GIT_CONFIG_GLOBAL:"/dev/null",GIT_CONFIG_NOSYSTEM:"1",GIT_TERMINAL_PROMPT:"0",LC_ALL:"C"};
  const git=(cwd,...args)=>execFileSync("git",["-c","core.hooksPath=/dev/null","-c","user.name=Test",
    "-c","user.email=test@makers.invalid",...args],{cwd,env,timeout:15000,encoding:"utf8",stdio:["ignore","pipe","pipe"]}).trim();
  const repo=join(dir,"root"), file=join(dir,"release.bundle"), clone=join(dir,"clone");
  const original={...root,history:"history/80001.json"};
  const record={origin:original.id,maker:original.maker,publisher:original.publisher,events:[]};
  git(dir,"init","-q","--template=","--object-format=sha1","-b","main",repo);
  writeFileSync(join(repo,"MatterLibrary.json"),JSON.stringify(record,null,2)+"\n");
  git(repo,"add",".");
  git(repo,"commit","-qm","Catalog");
  for (const [name,data] of Object.entries(kit.files)) writeFileSync(join(repo,name),data);
  git(repo,"add",".");
  git(repo,"commit","-qm","Source");
  git(repo,"bundle","create",file,"HEAD","refs/heads/main");
  const base=readFileSync(file);
  original.git={head:git(repo,"rev-parse","HEAD"),file:"git/80001.bundle",sha256:await hash(base),bytes:base.length};
  const {svc,call,headers}=await setup({credits:true});
  svc.catalog=new Map([[original.id,original]]);
  let reads=0;
  svc.env.ASSETS.fetch=async req=>{
    assert(!req.headers.has("cookie") && !req.headers.has("authorization"));
    const name=new URL(req.url).pathname.slice("/api/v1/".length);
    if(name==="recipes/80001.zip") return new Response(archive);
    if(name===original.git.file){reads++;return new Response(base);}
    if(name===original.history)return Response.json({...record,events:[{at:"2099-12-30T00:00:00Z",id:55}],git:original.git,sha256:original.sha256});
    return new Response(null,{status:404});
  };
  const id=(await call("alice","items/80001/fork",fork(0))).copy.id;
  const path="items/"+id;
  const download=async(status=200,who={})=>{
    const reply=await svc.fetch(new Request(origin+"/community/"+path+"/git",{headers:who}));
    assert.equal(reply.status,status);
    if (reply.ok) {
      const bytes=new Uint8Array(await reply.arrayBuffer());
      assert.equal(reply.headers.get("X-MatterLibrary-SHA256"),await hash(bytes));
      writeFileSync(file,bytes);
    }
  };
  await call("alice",path+"/save",edit(1,{publish:false,name:"Private work"}));
  await download(404);
  await call("alice",path+"/save",edit(2));
  await download();
  await download();
  assert.equal(reads,1);
  git(dir,"clone","-q","--template=","--origin","library",file,clone);
  const first=git(clone,"rev-parse","HEAD");
  assert.equal(git(clone,"rev-parse","HEAD^"),original.git.head);
  assert.equal(git(clone,"diff","HEAD^","HEAD","--","MatterLibrary.json"),"");
  assert.equal(git(clone,"rev-list","--count","HEAD"),"3");
  const hidden=edit(3,{mode:"required",price:10,settings:{towers:1,tint:"fef123"}});
  await call("alice",path+"/save",hidden);
  await download(403);
  await download(200,headers.alice);
  await download(403);
  const fields={towers:2,tint:"dd99ab"};
  for(let n=4;n<=70;n++) await call("alice",path+"/save",edit(n,{name:"Edition "+n,settings:fields}));
  await download();
  git(clone,"fetch","library");
  assert.equal(git(clone,"rev-parse","HEAD"),first);
  assert.equal(git(clone,"rev-parse","library/main~67"),first);
  assert.equal(git(clone,"rev-list","--count","library/main"),"70");
  assert.match(git(clone,"diff","HEAD","library/main","--","Tower.lua"),/dd99ab/);
  const log=git(clone,"log","--all","--patch");
  assert(!log.includes("fef123") && !log.includes("Private work"));
  git(clone,"fsck","--strict");
  await call("alice",path+"/save",edit(71,{mode:"closed"}));
  await download(403);
});

test("curated native releases belong only to the verified maker, without opening root edits",async()=>{
  const {svc,call}=await setup();
  const asset={...root,kind:"native",maker:"alice",publisher:"alice"};
  svc.catalog=new Map([[asset.id,asset]]);
  const url="items/"+asset.id;
  assert.deepEqual((await call(null,"index")).originals,[]);
  assert.deepEqual((await call("bob","index")).originals,[]);
  assert.deepEqual((await call("alice","index")).originals,[asset.id]);
  assert.equal((await call("alice",url)).ownsOriginal,true);
  assert.equal((await call("bob",url)).ownsOriginal,false);
  assert.equal((await call("bob",url)).downloadable,true);
  assert.equal((await call("alice",url)).mine,false);
  await call("alice",url+"/save",edit(0),403);
  await call("bob",url+"/fork",fork(0),403);
  const sameName={...bob,handle:"alice"};
  assert.deepEqual(svc.db.summary(sameName,svc.catalog).originals,[]);
  assert.equal(svc.db.originalOwner({...alice,role:"agent"},asset),false);
  assert.equal(svc.db.originalOwner({...alice,handle:"virtualmatter"},root),false);
});

async function administrator({svc,headers}) {
  const key=random();
  svc.db.signIn(await hash(key),"verified-admin","staff","admin",600);
  headers.staff={Cookie:"__Host-ml-session="+key,Origin:origin};
}
test("only a signed-in Virtual Matter admin can inspect or commit exact bulk selections",async()=>{
  const state=await setup();
  const {svc,call,headers}=state;
  await administrator(state);
  const review={action:"delete",ids:[root.id]};
  await call({},"admin",undefined,401);
  await call("alice","admin",undefined,403);
  await call("bob","admin/"+root.id,undefined,403);
  await call("alice","admin/batch",{...review,role:"admin",is_admin:true},403);
  await call({...headers.staff,Origin:"https://another.invalid"},"admin/batch",review,403);
  const agent=await call("staff","agents",{create:true});
  await call({Authorization:"Bearer "+agent.token},"admin",undefined,403);
  await call("staff","admin/preview",{...review,ids:[root.id,root.id]},400);
  await call("staff","admin/preview",{...review,ids:[root.id,88888]},404);
  await call("staff","admin/batch",{...review,nonce:random()},400);
  assert.equal((await call({},"items/"+root.id)).item.id,root.id);
  const preview=await call("staff","admin/preview",review);
  assert.deepEqual(preview.items.map(r=>r.id),review.ids);
  const confirm={...review,confirm:true,expected:preview.expected,nonce:random()};
  const result=await call("staff","admin/batch",confirm);
  assert.equal(result.count,1);
  assert.equal((await call("staff","admin/batch",confirm)).seq,result.seq);
  await call("staff","admin/batch",{...confirm,nonce:random()},409);
  await call({},"items/"+root.id,undefined,404);
  await call("alice","items/"+root.id+"/rate",{rating:5},404);
  assert.equal((await call("staff","admin")).trash[0].maker,root.maker);
  const restore={...review,action:"restore"};
  const undo=await call("staff","admin/preview",restore);
  await call("staff","admin/batch",{...restore,expected:undo.expected,confirm:true,nonce:random()});
  assert.equal((await call({},"items/"+root.id)).item.publisher,"virtualmatter");
  assert.equal(svc.db.one("SELECT count(*) n FROM library_action").n,2);
  svc.db.signIn(await hash(random()),"verified-admin","staff","maker",3600);
  await call("staff","admin",undefined,401);
});

function publicFetch(svc) {
  const env={...svc.env,COMMUNITY:{idFromName:s=>s,get:()=>svc}};
  return (path,options={})=>worker.fetch(new Request(origin+path,options),env);
}
async function batch(call,action,ids,extra={}) {
  const request={action,ids,...extra};
  const seen=await call("staff","admin/preview",request);
  return call("staff","admin/batch",{...request,expected:seen.expected,nonce:random(),confirm:true});
}

test("a full catalog batch is atomic across pages, APIs, Git, media, older events and restore",async()=>{
  const state=await setup();
  const {svc,call}=state;
  await administrator(state);
  const items=Array.from({length:603},(_,n)=>({...root,id:n+1000,origin:n+1000,name:"Test "+n,
    kind:n<375?"workshop":"native",maker:n<375?"virtualmatter":"other",tags:["stone"]}));
  const ids=items.map(x=>x.id);
  const media="a".repeat(24), shared="b".repeat(24);
  const testID=items.at(-1).id;
  items.at(-1).origin=7;
  const events=[{id:7,origin:7,design:7,shared:0,guest:{view:media}},...items.map(r=>({
    origin:r.origin,id:r.id,design:r.id,native:{related:[testID],views:[]}
  }))];
  const data={current:ids,events,briefs:["First brief"],designs:Object.fromEntries(events.map(e=>[e.id,
    {name:e.id===7?"Old name":"Test "+e.id,pictures:{small:shared}}]))};
  const pub=Object.fromEntries(items.map(r=>[r.origin,{id:r.id,title:r.name}]));
  svc.env.ASSETS.fetch=async req=>{
    const p=new URL(req.url).pathname;
    if (p.endsWith("catalog.json")) {
      const recipes=p.includes("/v1/")?items.slice(0,375):items;
      return Response.json({schema:"matterlibrary/v1",count:recipes.length,recipes});
    }
    if (p==="/publications.js") return new Response("const Publications = "+JSON.stringify(pub)+";\n");
    if (p==="/records.js") return new Response("const FactoryLog = "+JSON.stringify(data)+";\n");
    return new Response("fixture");
  };
  const get=publicFetch(svc);
  const latest=()=>get("/api/v2/catalog.json").then(r=>r.json());
  const log=async()=>JSON.parse((await (await get("/records.js")).text()).split(" = ")[1].trim().slice(0,-1));
  assert.equal((await get("/released/1000.json")).status,404);
  await call("alice","items/"+testID+"/rate",{rating:4});
  await batch(call,"tag",ids,{tag:"All pages"});
  assert((await latest()).recipes.every(r=>r.tags.join(",")==="stone,All pages"));
  const request={ids,action:"delete"};
  const review=await call("staff","admin/preview",request);
  await batch(call,"untag",[ids[0]],{tag:"all pages"});
  await call("staff","admin/batch",{...request,expected:review.expected,nonce:random(),confirm:true},409);
  assert.equal((await latest()).count,603);
  const native=ids.slice(375);
  const report=await batch(call,"delete",native);
  assert.equal(report.count,228);
  for (const p of ["/props/7","/props/7/front","/props/"+testID,"/git/"+testID+".git/HEAD",
      "/git/"+testID+".git/info/refs?service=git-upload-pack","/views/"+media+".webp",
      "/motion/"+media+".mp4","/community/items/"+testID,
      ...["v1","v2"].flatMap(v=>["recipes/"+testID+".zip","git/"+testID+".bundle","history/"+testID+".json"]
        .map(t=>"/api/"+v+"/"+t))]) {
    assert.equal((await get(p)).status,404,p);
    if (!p.startsWith("/community") && !p.includes("service="))
      assert.equal((await get(p,{method:"HEAD"})).status,404,p);
  }
  assert.equal((await get("/views/"+shared+".webp")).status,200);
  assert.equal((await call({},"index")).counts[testID],undefined);
  assert.equal((await call("staff","admin")).trash.length,228);
  const current=await log();
  assert.equal(current.current.length,375);
  assert.equal(current.designs[7],undefined);
  assert(!JSON.stringify(current).includes("First brief"));
  assert(current.events.every(e=>!e.native.related.length));
  assert(!(await (await get("/publications.js")).text()).includes(items.at(-1).name));
  assert.equal((await latest()).count,375);
  await batch(call,"delete",ids.slice(0,375));
  assert.equal((await latest()).count,0);
  assert.equal((await (await get("/api/v1/catalog.json")).json()).count,0);
  assert.equal((await log()).events.length,0);
  await batch(call,"restore",ids);
  assert.equal((await latest()).count,603);
  assert.equal((await log()).events.length,604);
  assert.equal((await call({},"index")).counts[testID].total,4);
  assert.equal((await call("staff","admin")).trash.length,0);
});

test("admin edits published remixes without taking credit, changing terms or reading drafts",async()=>{
  const state=await setup({credits:true});
  const {svc,call}=state;
  await administrator(state);
  const id=(await call("alice","items/"+root.id+"/fork",fork(0))).copy.id;
  const page="admin/"+id;
  await call("staff",page,undefined,404);
  await call("staff","admin/preview",{action:"delete",ids:[id]},404);
  await call("alice","items/"+id+"/save",edit(1,{mode:"required",price:10}));
  const initial=await call("staff",page);
  const save={action:"edit",expected:initial.expected,nonce:random(),confirm:true};
  await call("staff",page,{...save,patch:{maker:"staff",price:0}},400);
  const secret="ff7801";
  await call("staff",page,{...save,patch:{name:"New title",settings:{towers:2,tint:secret}}});
  const view=await call({},"items/"+id);
  assert.equal(view.item.publisher,"alice");
  assert.equal(view.item.maker,"alice");
  assert.equal(view.item.price,10);
  assert.equal(view.item.name,"New title");
  assert.equal(view.tree.at(-1).actor,"staff");
  assert(!JSON.stringify(view).includes(secret));
  assert.equal((await call("alice","items/"+id)).settings.tint,secret);
  await call("staff",page,{...save,nonce:random(),patch:{name:"Stale title"}},409);
  const review=await call("staff","admin/preview",{action:"delete",ids:[root.id]});
  assert.deepEqual(review.affected.map(item=>item.id),[id]);
  await batch(call,"delete",[root.id]);
  assert.equal((await call("alice","index")).mine.length,0);
  await call("alice","items/"+id+"/source",undefined,404);
  await batch(call,"restore",[root.id]);
  assert.equal((await call("alice","index")).mine.length,1);
  await batch(call,"delete",[id]);
  await batch(call,"delete",[root.id]);
  await batch(call,"restore",[root.id]);
  await call("alice","items/"+id,undefined,404);
  assert.equal((await call({},"items/"+root.id)).tree.length,0);
  assert.deepEqual([...svc.db.hidden()],[id]);
});

test("admin corrections are append-only, survive restart and publish matching Git and ZIP bytes",async t=>{
  const dir=mkdtempSync(join(tmpdir(),"library-edits-"));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const env={PATH:process.env.PATH,HOME:dir,GIT_CONFIG_GLOBAL:"/dev/null",GIT_CONFIG_NOSYSTEM:"1",GIT_TERMINAL_PROMPT:"0",LC_ALL:"C"};
  const git=(cwd,...args)=>execFileSync("git",["-c","core.hooksPath=/dev/null","-c","user.name=Test",
    "-c","user.email=test@makers.invalid",...args],{cwd,env,timeout:15000,encoding:"utf8",stdio:["ignore","pipe","pipe"]}).trim();
  const repo=join(dir,"root"), file=join(dir,"release.bundle"), clone=join(dir,"clone");
  const original={...root,archive:"recipes/80001.zip",kind:"study",origin:root.id,history:"history/80001.json",
    defaultVpm:32,publisher:"archive",tags:["stone"]};
  const record={origin:original.id,maker:original.maker,publisher:original.publisher,events:[]};
  git(dir,"init","-q","--template=","--object-format=sha1","-b","main",repo);
  writeFileSync(join(repo,"MatterLibrary.json"),JSON.stringify(record,null,2)+"\n");
  git(repo,"add",".");
  git(repo,"commit","-qm","Catalog");
  const initial=git(repo,"rev-parse","HEAD");
  for (const [name,data] of Object.entries(kit.files)) writeFileSync(join(repo,name),data);
  git(repo,"add",".");
  git(repo,"commit","-qm","Source");
  git(repo,"bundle","create",file,"HEAD","refs/heads/main");
  const base=readFileSync(file);
  const head=git(repo,"rev-parse","HEAD");
  original.git={head,catalog:initial,file:"git/80001.bundle",sha256:await hash(base),bytes:base.length};
  const files=Object.fromEntries(git(repo,"ls-tree","-r","HEAD").split("\n").map(line=>{
    const [props,path]=line.split("\t");
    return [path,props.split(" ")[2]];
  }));
  const tree={head,files,objects:git(repo,"rev-list","--objects","--no-object-names","HEAD").split("\n")};
  const state=await setup({remixes:false});
  await administrator(state);
  const {svc,call}=state;
  svc.env.ASSETS.fetch=async req=>{
    const path=new URL(req.url).pathname;
    if(path.endsWith("catalog.json")) return Response.json({schema:"matterlibrary/v1",count:1,recipes:[original]});
    if(path==="/records.js") return new Response("const FactoryLog = "+JSON.stringify({
      events:[{id:root.id,origin:root.id,design:root.id,model:"maker",brief:"Stone tower"}],
      designs:{[root.id]:{name:root.name,pictures:{small:"a".repeat(24)}}},current:[root.id],briefs:[]})+";");
    if(path==="/publications.js") return new Response('const Publications = {"80001":{"id":80001}};');
    if(path==="/released/80001.json") return Response.json(tree);
    if(path.endsWith(original.archive)) return new Response(archive);
    if(path.endsWith(original.git.file)) return new Response(base);
    if(path.endsWith(original.history)) return Response.json({...record,git:original.git,sha256:original.sha256});
    return new Response(null,{status:404});
  };
  const page="admin/"+root.id;
  const before=await call("staff",page);
  const request={action:"edit",expected:before.expected,nonce:random(),confirm:true};
  assert.deepEqual(before.files,["Tower.lua","README.md"]);
  await call("staff",page+"/file?path=../README.md",undefined,404);
  await call("staff",page,{...request,patch:{},file:{path:"recipe.json",content:"{}"}},400);
  await call("staff",page,{...request,patch:{maker:"staff"}},400);
  await call("staff",page,{...request,patch:{defaultVpm:0}},400);
  const edit={...request,patch:{name:"New tower",brief:"Do not parse </script>",tags:["tower"],defaultVpm:64}};
  const success=await call("staff",page,edit);
  assert.equal((await call("staff",page,edit)).seq,success.seq);
  await call("staff",page,{...edit,nonce:random()},409);
  const next=await call("staff",page);
  const uploaded={path:"Tower.lua",content:"return 7\n"};
  await call("staff",page,{...request,expected:next.expected,nonce:random(),patch:{},file:uploaded});
  assert.equal((await call("staff",page+"/file?path=Tower.lua")).content,uploaded.content);
  const restart=new LibraryCommunity({storage:svc.db.storage},svc.env);
  const get=publicFetch(restart);
  assert(!(await (await get("/records.js")).text()).includes("</script>"));
  const item=(await (await get("/api/v2/catalog.json")).json()).recipes[0];
  assert.equal(item.publisher,"archive");
  assert.equal(item.name,"New tower");
  assert.equal(item.git.parents[0],head);
  const doc=await (await get("/api/v1/"+item.history)).json();
  assert.equal(doc.edits.length,2);
  assert.equal(doc.edits[1].delta[0].path,uploaded.path);
  assert.deepEqual(doc.git,item.git);
  const zip=new Uint8Array(await (await get("/api/v1/"+item.archive)).arrayBuffer());
  assert.equal(await hash(zip),item.sha256);
  const unpacked=unzipSync(zip);
  assert.equal(JSON.parse(strFromU8(unpacked["recipe.json"])).defaultVpm,64);
  assert.equal(strFromU8(unpacked[uploaded.path]),uploaded.content);
  const bytes=new Uint8Array(await (await get("/api/v2/"+item.git.file)).arrayBuffer());
  assert.equal(await hash(bytes),item.git.sha256);
  writeFileSync(file,bytes);
  git(dir,"clone","-q","--template=",file,clone);
  assert.equal(git(clone,"rev-parse","HEAD~2"),head);
  assert.equal(git(clone,"rev-parse","HEAD"),item.git.head);
  assert.equal(git(clone,"log","-1","--format=%an"),"@staff");
  git(clone,"fsck","--strict");
  for (const [path,raw] of Object.entries(unpacked)) assert.deepEqual(new Uint8Array(readFileSync(join(clone,path))),raw);
  const info=await get("/git/80001.git/info/refs?service=git-upload-pack");
  assert((await info.text()).includes(item.git.head));
  assert.equal((await get("/git/80001.git/HEAD")).status,404);
});

test("approved maker exports share one public release gate and never receive a Try permission",async t=>{
  const {svc,call}=await setup({remixes:false});
  const base={...root,kind:"study",git:{head:"a".repeat(40)},inventory:{sha256:"c".repeat(64)}};
  svc.catalog=new Map([[base.id,base]]);
  const id=1500000000;
  const row={...base,id,kind:"native",sourceOnly:true,maker:"alice",publisher:"alice",
    preview:origin+"/views/"+id+"a".repeat(14)+".webp"};
  let active=true;
  const get=path=>svc.fetch(new Request(origin+path));
  const remote=t.mock.method(globalThis,"fetch",async(raw,init)=>{
    const u=new URL(raw);
    assert.equal(u.origin,"https://make.virtualmatter.ai");
    assert.equal(init.redirect,"error");
    assert(!new Headers(init.headers).has("Cookie")&&!new Headers(init.headers).has("Authorization"));
    if(u.pathname.endsWith("/publications"))return Response.json({recipes:active?[row]:[],more:false});
    if(!active)return new Response(null,{status:404});
    if(u.pathname.endsWith("/record"))return Response.json(row);
    return new Response("snapshot");
  });
  assert.equal((await call({},"index")).installs,undefined);
  assert.equal(remote.mock.calls.length,0);
  svc.env.PACKAGE_IMPORTS="enabled";
  svc.env.PACKAGE_TRIES=[base.id+"@"+base.git.head,id+"@"+row.git.head].join(",");
  const index=await call({},"index");
  assert(index.installs[base.id].try);
  assert(!index.installs[id].try);
  assert.deepEqual(index.packages,[row]);
  svc.env.PACKAGE_TRIES=base.id+"@"+"e".repeat(40);
  assert(!(await call({},"index")).installs[base.id].try);
  const catalog=async()=>await (await get("/api/v2/catalog.json")).json();
  assert.equal((await catalog()).count,2);
  const paths=["/api/v2/recipes/"+id+".zip","/api/v2/inventory/"+id+".json","/api/v1/git/"+id+".bundle",
    "/api/v2/history/"+id+".json","/props/"+id,new URL(row.preview).pathname];
  for(const path of paths)assert.equal((await get(path)).status,200,path);
  await call("alice","items/"+id+"/rate",{rating:5});
  const info=await call({},"items/"+id);
  assert.equal(info.item.maker,"alice");
  assert.equal(info.item.mode,"closed");
  active=false;
  assert.equal((await catalog()).count,1);
  assert.equal((await call({},"index")).packages.length,0);
  for(const path of paths)assert.equal((await get(path)).status,404,path);
  await call({},"items/"+id,undefined,404);
});

test("a fresh or partially restored database cannot disclose suppressed packages",async()=>{
  const state=await setup();
  const {svc,call}=state;
  await administrator(state);
  const reopen=ids=>new LibraryCommunity({storage:svc.db.storage},{...svc.env,REQUIRED_PUBLICATION_IDS:ids});
  const guarded=reopen(String(root.id));
  for (const path of ["/community/index","/api/v2/catalog.json","/api/v2/recipes/80001.zip","/records.js"])
    assert.equal((await publicFetch(guarded)(path)).status,503);
  await batch(call,"delete",[root.id]);
  const after=reopen(String(root.id));
  assert.equal(after.policyReady,true);
  assert.equal((await publicFetch(after)("/api/v2/recipes/80001.zip")).status,404);
  assert.equal(reopen(root.id+",80002").policyReady,false);
  assert.equal(reopen("").policyReady,false);
  await batch(call,"restore",[root.id]);
  assert.equal(reopen(String(root.id)).policyReady,true);
});
