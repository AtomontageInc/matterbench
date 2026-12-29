import assert from "node:assert/strict";
import {test} from "node:test";
import {strToU8,strFromU8,zipSync,unzipSync} from "fflate";
import {studioZip} from "./editions.mjs";
import {Publications} from "./publications.mjs";
import {hash} from "./kit.mjs";

const uid="a".repeat(32), second="b".repeat(32);
const entry="Studies/ML Test.lua";
const manifest={id:81,kind:"study",assetUids:{
  [uid]:{type:"LuaFile",member:entry},
  [second]:{type:"AudioFile",member:"Studies/ML Test bed.ogg"}
}};
const kit=meta=>zipSync({"recipe.json":strToU8(JSON.stringify(meta)),
  [entry]:strToU8("return {}"),"Studies/ML Test bed.ogg":strToU8("OggS")});
const original=kit(manifest);
const row={id:81,kind:"study",bytes:original.length,sha256:await hash(original),archive:"recipes/81.zip"};

test("Studio files get exactly the published UIDs, leaving immutable API bytes alone",()=>{
  const ready=unzipSync(studioZip(row,original));
  assert.equal(Object.keys(ready).length,5);
  assert.equal(strFromU8(ready[entry+".zma"]),
    '<?xml version="1.0" encoding="utf-8"?>\n<atomontage>\n\t<file>ML Test.lua</file>\n\t<name>ML Test</name>\n\t<id>'+uid+'</id>\n\t<type>LuaFile</type>\n</atomontage>\n');
  assert.match(strFromU8(ready["Studies/ML Test bed.ogg.zma"]),new RegExp("<id>"+second+"</id>"));
  for (const [member,data] of Object.entries(unzipSync(original))) assert.deepEqual(ready[member],data);
  assert.equal(studioZip({...row,kind:"native"},original),original);
  const old=kit({id:81,kind:"study"});
  assert.equal(studioZip(row,old),old);
});

test("incomplete or conflicting UID records cannot produce a Studio download",()=>{
  for (const assetUids of [{}, {[uid]:manifest.assetUids[uid]}, {...manifest.assetUids,[uid]:{member:entry,type:"Prefab"}},
    {...manifest.assetUids,[second]:manifest.assetUids[uid]}, {...manifest.assetUids, [uid]:{type:"LuaFile",member:"../Test.lua"}},
    {"0":manifest.assetUids[uid]}]) {
    assert.throws(()=>studioZip(row,kit({...manifest,assetUids})));
  }
});

test("Studio ZIPs share the same visibility policy and require the pinned digest",async()=>{
  const hidden=new Set();
  const api=new Publications({db:{rows:()=>[],hidden:()=>hidden},
    inventory:async()=>new Map([[81,row]]),asset:async()=>new Response(original),
    env:{ASSETS:{fetch:async()=>new Response(original)}}});
  const get=(query="",method="GET")=>api.serve(new Request("https://library.virtualmatter.ai/api/v2/recipes/81.zip"+query,{method}));
  assert.deepEqual(new Uint8Array(await (await get()).arrayBuffer()),original);
  const result=await get("?studio=1");
  assert.equal(result.status,200);
  assert.equal(result.headers.get("Cache-Control"),"no-store");
  assert.ok(unzipSync(new Uint8Array(await result.arrayBuffer()))[entry+".zma"]);
  assert.equal((await get("?studio=1","HEAD")).body,null);
  hidden.add(81);
  assert.equal((await get("?studio=1")).status,404);
  hidden.clear();
  api.service.asset=async()=>new Response(new Uint8Array(20));
  await assert.rejects(get("?studio=1"));
});

test("UID plans honor removal and never advertise a stale source inventory",async()=>{
  const listing={...row,inventory:{file:"inventory/81.json"}}, hidden=new Set();
  const current=new Map([[81,listing]]);
  const api=new Publications({db:{rows:()=>[],hidden:()=>hidden},
    inventory:async()=>current,env:{ASSETS:{fetch:async()=>new Response("public inventory")}}});
  const get=(id=81)=>api.serve(new Request("https://library.virtualmatter.ai/api/v2/inventory/"+id+".json"));
  assert.equal(await (await get()).text(),"public inventory");
  assert.equal((await get(82)).status,404);
  hidden.add(81);
  assert.equal((await get()).status,404);
  hidden.clear();
  api.overlay.set(81,{metadata:{name:"New name"},edition:{base:listing.sha256,record:{sha256:"c".repeat(64)}}});
  assert.equal((await get()).status,404);
  assert.equal(api.catalog(current).get(81).inventory,undefined);
  assert.equal(current.get(81).inventory.file,"inventory/81.json");
});
