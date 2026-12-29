// Real stock Git clients communicate only with a loopback test server.
import test from "node:test";
import assert from "node:assert/strict";
import {createServer} from "node:http";
import {mkdtemp,readFile,rm,writeFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {execFile} from "node:child_process";
import {promisify} from "node:util";
import {readGit} from "./read_git.mjs";
const run=promisify(execFile);
const origin="https://library.virtualmatter.ai";
const route="/git/123.git/";
const ad="info/refs?service=git-upload-pack";

test("one-branch read-only Git service supports clone and fetch using identical released objects",async t=>{
  const folder=await mkdtemp(join(tmpdir(),"library-test-"));
  const home=join(folder,"source"),dest=join(folder,"clone"),bundle=join(folder,"123.bundle");
  const env={PATH:process.env.PATH,HOME:folder,GIT_CONFIG_GLOBAL:"/dev/null",GIT_CONFIG_NOSYSTEM:"1",GIT_TERMINAL_PROMPT:"0",LC_ALL:"C"};
  const git=async(cwd,...args)=>(await run("git",["-c","core.hooksPath=/dev/null","-c","user.name=Test","-c","user.email=test@makers.invalid",...args],
    {cwd,env,timeout:15000})).stdout.trim();
  const assets={ASSETS:{async fetch(req){
    if (req.url!==origin+"/api/v1/git/123.bundle") return new Response(null,{status:404});
    assert.equal(req.headers.has("authorization"),false);
    return new Response(await readFile(bundle));
  }}};
  const calls=[];
  const server=createServer(async(req,res)=>{
    const chunks=[];
    for await(const part of req) chunks.push(part);
    const uri=new URL(req.url,origin);
    const result=await readGit(new Request(uri,{method:req.method,headers:req.headers,
      body:req.method==="POST"?Buffer.concat(chunks):undefined}),assets,uri);
    calls.push([req.method,req.url,result.status]);
    res.writeHead(result.status,Object.fromEntries(result.headers));
    res.end(Buffer.from(await result.arrayBuffer()));
  });
  t.after(async()=>{
    server.close();
    await rm(folder,{recursive:true,force:true});
  });
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  const remote="http://127.0.0.1:"+server.address().port+route;
  const release=async value=>{
    await writeFile(join(home,"Recipe.lua"),value);
    await git(home,"add","Recipe.lua");
    await git(home,"commit","-qm","Published edit");
    await git(home,"bundle","create",bundle,"HEAD","refs/heads/main");
    return git(home,"rev-parse","HEAD");
  };
  await git(folder,"init","--object-format=sha1","-q","--template=","-b","main",home);
  const a=await release("return 3\n");
  await git(folder,"clone","--origin","library","--template=","--",remote,dest);
  assert.deepEqual(calls,[["GET",route+ad,200],["POST",route+"git-upload-pack",200]]);
  assert.equal(await git(dest,"rev-parse","HEAD"),a);
  const b=await release("return 4\n");
  await git(dest,"fetch","library");
  assert.equal(await git(dest,"rev-parse","library/main"),b);
  assert.equal(await git(dest,"rev-parse","library/main^"),a);
  await git(dest,"fsck","--strict");
  assert.equal(await readFile(join(dest,"Recipe.lua"),"utf8"),"return 3\n");
  assert.equal((await fetch(remote+"info/refs?service=git-receive-pack")).status,403);
  assert.equal((await fetch(remote+"git-receive-pack",{method:"POST"})).status,403);
  assert.equal((await fetch(remote+"config")).status,404);
  assert.equal((await fetch(remote+"git-upload-pack",{method:"POST",body:"ignored"})).status,405);
  const invalid=await fetch(remote+"git-upload-pack",{method:"POST",headers:{"Content-Type":"application/x-git-upload-pack-request"},
    body:"0032want "+a+"\n00000009done\n"});
  assert.equal(invalid.status,400);

  // The clone URL is always public. A Git client's cookies or authorization
  // must never turn it into the owner's private download route.
  const exposed=new URL(origin+"/git/1000001.git/"+ad);
  const request=new Request(exposed,{headers:{Cookie:"viewer=private",Authorization:"private"}});
  const lookups=[];
  let open=true;
  const dynamic={...assets,REMIXES:"enabled",COMMUNITY:{
    idFromName:name=>name,
    get:name=>({fetch:async r=>{
      lookups.push(r.url);
      assert.equal(name,"library-v1");
      assert.equal(r.method,"GET");
      assert(!r.headers.has("cookie") && !r.headers.has("authorization"));
      if (!open) return new Response(null,{status:403});
      return new Response(await readFile(bundle));
    }})
  }};
  const info=await readGit(request,dynamic,exposed);
  assert.equal(info.status,200);
  assert((await info.text()).includes(b+" refs/heads/main"));
  open=false;
  assert.equal((await readGit(request,dynamic,exposed)).status,404);
  assert.equal((await readGit(request,{...dynamic,REMIXES:"off"},exposed)).status,404);
  assert.deepEqual(lookups,Array(2).fill(origin+"/community/items/1000001/git"));
});
