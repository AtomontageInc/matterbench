// An edition can replace text at known paths only. The Worker never accepts
// an uploaded archive, executes scripts, or recompresses binary model assets.
import {inflateSync,zipSync,strToU8} from "fflate";
import {check,hash} from "./kit.mjs";
import {stamp} from "./store.mjs";
import {History} from "./bundle.mjs";

const decode=bytes=>new TextDecoder("utf-8",{fatal:true}).decode(bytes);
const editable=path=>/\.(lua|md|aePrefab|aeTexture)$/.test(path);
const limit=base=>base.kind==="native" ? 25*1024*1024 : 5000000;
const record=async bytes=>({bytes:bytes.length,sha256:await hash(bytes)});
const raw=async(service,reference,file)=>{
  const data=new Uint8Array(await (await service.asset(file)).arrayBuffer());
  check(data.length===reference.bytes && await hash(data)===reference.sha256,"Release unavailable.",503);
  return data;
};
async function index(service,base) {
  const url="https://library.virtualmatter.ai/released/"+base.id+".json";
  const r=await service.env.ASSETS.fetch(new Request(url));
  check(r.ok,"The source index needs to be updated.",503);
  const tree=await r.json();
  check(tree.head===base.git.head && tree.files[base.entry] && tree.files["recipe.json"] &&
    tree.files["MatterLibrary.json"],"The release changed. Reload the page.",409);
  return tree;
}
export async function sourceFiles(service,base) {
  const tree=await index(service,base);
  const order=[base.entry,base.install,"README.md"];
  const priority=s=>order.includes(s)?order.indexOf(s):3;
  return Object.keys(tree.files).filter(editable).sort((a,b)=>priority(a)-priority(b)||a.localeCompare(b));
}
function currentFiles(db,id) {
  const changes=db.rows("SELECT f.path,f.content FROM library_file f JOIN "+
    "(SELECT path,max(seq) seq FROM library_file WHERE asset=? GROUP BY path) latest "+
    "ON f.path=latest.path AND f.seq=latest.seq WHERE f.asset=?",id,id);
  return new Map(changes.map(r=>[r.path,new Uint8Array(r.content)]));
}

// The release exporter emits ordinary single-disk ZIPs without descriptors,
// encryption, ZIP64 or comments. Copy compressed entries byte-for-byte, then
// update only their central directory offsets. Reject other containers.
function directory(bytes) {
  const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  const end=bytes.length-22;
  const u32=n=>v.getUint32(n,true), u16=n=>v.getUint16(n,true);
  const valid=ok=>check(ok,"Unsupported source release.",503);
  valid(end>0 && u32(end)===0x06054b50 && !u32(end+4) && !u16(end+20));
  const n=u16(end+10), offset=u32(end+16), files=new Map();
  valid(n<=1024 && n===u16(end+8) && offset+u32(end+12)===end);
  let p=offset;
  for (let i=0;i<n;i++) {
    valid(u32(p)===0x02014b50 && !(u16(p+8)&~2048));
    const at=u32(p+42), length=u32(p+20), size=u32(p+24), method=u16(p+10);
    const next=p+46+u16(p+28)+u16(p+30)+u16(p+32);
    const path=decode(bytes.subarray(p+46,p+46+u16(p+28)));
    valid(!files.has(path) && u32(at)===0x04034b50 && (method===0 || method===8));
    const data=at+30+u16(at+26)+u16(at+28);
    valid(data+length<=offset && next<=end && path===decode(bytes.subarray(at+30,at+30+u16(at+26))));
    files.set(path,{size,header:bytes.subarray(p,next),entry:bytes.subarray(at,data+length),
      read:()=>method===0 ? bytes.subarray(data,data+length) : inflateSync(bytes.subarray(data,data+length))});
    p=next;
  }
  valid(p===end);
  return files;
}
function replace(base,entries,changes) {
  const patch=directory(zipSync(Object.fromEntries(changes),{level:5,mtime:new Date(2000,0,1)}));
  for (const [path,file] of patch) {
    check(entries.has(path),"Choose an existing file.");
    entries.set(path,file);
  }
  return assemble(base,entries);
}
function assemble(base,entries) {
  const members=[...entries.values()];
  const size=members.reduce((n,x)=>n+x.entry.length+x.header.length,22);
  const expanded=members.reduce((n,x)=>n+x.size,0);
  check(size<=limit(base) && expanded<=(base.kind==="native" ? 45*1024*1024 : 12000000),
    "This change exceeds the recipe size limit.",413);
  const out=new Uint8Array(size), v=new DataView(out.buffer);
  let at=0, p=members.reduce((n,x)=>n+x.entry.length,0);
  for (const m of members) {
    out.set(m.entry,at);
    out.set(m.header,p);
    v.setUint32(p+42,at,true);
    at+=m.entry.length;
    p+=m.header.length;
  }
  v.setUint32(p,0x06054b50,true);
  v.setUint16(p+8,members.length,true);
  v.setUint16(p+10,members.length,true);
  v.setUint32(p+12,p-at,true);
  v.setUint32(p+16,at,true);
  return out;
}
// The immutable source ZIP remains byte-for-byte verifiable by existing clients.
// Studio downloads carry each published Lua/audio UID in a sibling .zma as well.
export function studioZip(row,bytes) {
  if (row.kind==="native") return bytes;
  const entries=directory(bytes);
  const manifest=entries.get("recipe.json");
  check(manifest && manifest.size<1000000,"Missing recipe metadata.",503);
  const meta=JSON.parse(decode(manifest.read()));
  check(meta.kind===row.kind && meta.id===row.id,"Mismatched recipe metadata.",503);
  if (!Object.hasOwn(meta,"assetUids")) return bytes;
  const sidecars=new Map(), required=[...entries.keys()].filter(k=>/^(?:Studies|Montage)\//.test(k));
  for (const [uid,record] of Object.entries(meta.assetUids)) {
    const {type,member}=record;
    const valid=typeof member==="string" && entries.has(member) && required.includes(member) &&
      !sidecars.has(member+".zma") && !entries.has(member+".zma") &&
      /^[a-f0-9]{32}$/.test(uid) && !/^0+$/.test(uid) &&
      ((type==="LuaFile" && member.endsWith(".lua"))||(type==="AudioFile" && member.endsWith(".ogg")));
    check(valid,"Invalid asset UID binding.",503);
    const file=member.split("/").pop();
    check(/^[A-Za-z0-9][A-Za-z0-9_. -]{0,89}$/.test(file),"Invalid asset label.",503);
    sidecars.set(member+".zma",strToU8('<?xml version="1.0" encoding="utf-8"?>\n<atomontage>\n'+
      '\t<file>'+file+'</file>\n\t<name>'+file.slice(0,-4)+'</name>\n'+
      '\t<id>'+uid+'</id>\n\t<type>'+type+'</type>\n</atomontage>\n'));
  }
  check(sidecars.size===required.length && sidecars.size>0,"Incomplete asset UIDs.",503);
  const added=directory(zipSync(Object.fromEntries(sidecars),{level:5,mtime:new Date(2000,0,1)}));
  for (const [path,file] of added) entries.set(path,file);
  return assemble(row,entries);
}
export async function studioDownload(service,row,edited) {
  const bytes=edited ? await downloadEdition(service,row,false) : await raw(service,row,row.archive);
  return studioZip(row,bytes);
}
async function archive(service,base) {
  return directory(await raw(service,base,base.archive));
}
export async function readSource(service,base,path) {
  check(editable(path) && (await sourceFiles(service,base)).includes(path),"Choose an existing source file.",404);
  const row=service.db.one("SELECT content FROM library_file WHERE asset=? AND path=? ORDER BY seq DESC LIMIT 1",base.id,path);
  return decode(row ? new Uint8Array(row.content) : (await archive(service,base)).get(path).read());
}
function priorGit(service,base) {
  const history=new History();
  const rows=service.db.rows("SELECT oid,packed FROM library_object WHERE asset=? ORDER BY rowid",base.id);
  for (const row of rows) {
    const bytes=new Uint8Array(row.packed);
    history.objects.set(row.oid,bytes);
    history.bytes+=bytes.length;
  }
  return history;
}
async function asBundle(service,base,history,head) {
  const bytes=await raw(service,base.git,base.git.file);
  const bundle=await history.bundle(bytes,head);
  check(bundle.length<=limit(base),"The Git history would exceed the download limit.",413);
  return bundle;
}
export async function downloadEdition(service,row,git) {
  const base=(await service.inventory()).get(row.id);
  const data=git ? await asBundle(service,base,priorGit(service,base),row.git.head)
    : replace(base,await archive(service,base),currentFiles(service.db,base.id));
  const expected=git ? row.git : row;
  check(data.length===expected.bytes && await hash(data)===expected.sha256,"This edition is unavailable.",503);
  return data;
}
async function revisedZip(service,base,changed,values,file) {
  const archiveFiles=await archive(service,base);
  const content=key=>changed.get(key)||archiveFiles.get(key).read();
  const meta=JSON.parse(decode(content("recipe.json")));
  check(meta.id===base.id && meta.entry===base.entry,"Unexpected recipe identity.",503);
  const files=new Map();
  let source;
  if (file!=null) {
    const {path,content:value}=file;
    check(typeof path==="string" && editable(path) && archiveFiles.has(path),"Choose an existing text file.");
    check(typeof value==="string" && value.trim() && !value.includes("\0") &&
      !/[\uD800-\uDFFF]/u.test(value),"Provide nonempty UTF-8 text.");
    const bytes=strToU8(value);
    check(bytes.length<=512*1024,"Edit one text file of up to 512 KiB.",413);
    const from=await hash(content(path)), to=await hash(bytes);
    check(from!==to,"The file has not changed.");
    source={key:"file",path,from,to};
    files.set(path,bytes);
    if (meta.kind==="native") meta.sha256[path]=to;
  }
  meta.name=values.name;
  meta.defaultVpm=values.defaultVpm;
  if (meta.resolution) meta.resolution.defaultVpm=values.defaultVpm;
  const manifest=strToU8(JSON.stringify(meta,null,2)+"\n");
  if (await hash(manifest)!==await hash(content("recipe.json"))) files.set("recipe.json",manifest);
  for (const [name,value] of files) changed.set(name,value);
  return {files,source,zip:await record(replace(base,archiveFiles,changed))};
}
export async function prepareEdition(service,base,current,values,file,actor) {
  const tree=await index(service,base);
  const changed=currentFiles(service.db,base.id);
  const {files,source,zip}=await revisedZip(service,base,changed,values,file);
  const history=priorGit(service,base);
  for (const oid of tree.objects) history.objects.set(oid,null);
  const previous=new Set(history.objects.keys());
  for (const [path,bytes] of changed) {
    check(Object.hasOwn(tree.files,path),"File missing from source history.",503);
    tree.files[path]=bytes;
  }
  const at=stamp();
  const parents=[...(current.git.parents||[]),current.git.head];
  check(parents.length<=1024,"This recipe has reached its Git history limit.",413);
  const head=await history.correction(current.git.head,tree.files,actor.handle,at,base.id,values.name,zip.sha256);
  const bundle=await record(await asBundle(service,base,history,head));
  const objects=[...history.objects].filter(([oid,entry])=>entry && !previous.has(oid));
  const git={...base.git,...bundle,parents,head};
  const sourceChanged=!!source||!!service.management.public.overlay.get(base.id)?.edition?.sourceChanged;
  return {files,source,objects,edition:{base:base.sha256,sourceChanged,record:{...zip,git,revisedAt:at}}};
}
export function persistEdition(db,id,seq,{objects,files}) {
  for (const [path,bytes] of files) db.run("INSERT INTO library_file VALUES(?,?,?,?)",id,path,seq,bytes);
  for (const [oid,bytes] of objects) db.run("INSERT INTO library_object VALUES(?,?,?)",id,oid,bytes);
}
