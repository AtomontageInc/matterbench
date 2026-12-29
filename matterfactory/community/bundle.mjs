// Append regular blob, tree and commit objects to an existing verified pack.
// The original release commits keep their exact IDs across independent exports.
// No private branch refs, repository configuration, locks or credentials travel.
import {strToU8,zlibSync} from "fflate";
import {check,hash,filesFor} from "./kit.mjs";

const join=(pieces)=>{
  const out=new Uint8Array(pieces.reduce((n,x)=>n+x.length,0));
  let offset=0;
  for (const x of pieces) {out.set(x,offset);offset+=x.length;}
  return out;
};
const hex=data=>Array.from(data,x=>x.toString(16).padStart(2,"0")).join("");
const gitID=async data=>new Uint8Array(await crypto.subtle.digest("SHA-1",data));
const asBytes=key=>new Uint8Array(key.match(/../g).map(s=>parseInt(s,16)));

function packEntry(type,content) {
  const num={commit:1,tree:2,blob:3}[type];
  const size=content.length;
  const header=[(num<<4) | (size & 15)];
  for(let n=size>>>4;n;n>>>=7) {
    header[header.length-1]|=128;
    header.push(n&127);
  }
  return join([new Uint8Array(header),zlibSync(content,{level:3})]);
}

export class History {
  constructor() {
    this.objects=new Map();
    this.bytes=0;
    this.cache=new WeakMap();
  }
  async store(type,content,existing=false) {
    if (this.cache.has(content)) return this.cache.get(content);
    const id=hex(await gitID(join([strToU8(type+" "+content.length+"\0"),content])));
    this.cache.set(content,id);
    if (!this.objects.has(id)) {
      const entry=existing ? null : packEntry(type,content);
      this.bytes+=entry?.length || 0;
      check(this.bytes<=8*1024*1024,"This Git export is too large. The full timeline and ZIP are available.",413);
      this.objects.set(id,entry);
    }
    return id;
  }
  async tree(files) {
    const dir=new Map();
    for(const [path,value] of Object.entries(files)) {
      let parent=dir;
      const parts=path.split("/");
      const name=parts.pop();
      for(const part of parts) {
        if(!parent.has(part+"/")) parent.set(part+"/",new Map());
        parent=parent.get(part+"/");
      }
      parent.set(name,value);
    }
    const write=async folder=>{
      const entries=[];
      for(const name of [...folder.keys()].sort()) {
        const data=folder.get(name);
        const child=data instanceof Map;
        const id=child ? await write(data) : typeof data==="string" ? data : await this.store("blob",data);
        entries.push(strToU8((child ? "40000 "+name.slice(0,-1) : "100644 "+name)+"\0"),asBytes(id));
      }
      return this.store("tree",join(entries));
    };
    return write(dir);
  }
  async commit(parent,version,files) {
    const tree=await this.tree(files);
    const signer=handle=>"@"+handle+" <"+handle+"@makers.invalid> "+Math.floor(Date.parse(version.at)/1000)+" +0000";
    const message="MatterLibrary #"+version.id+" v"+version.rev+" · "+version.name+"\n\n"+
      "Remixed from #"+version.parent+" v"+version.parentRev+" by @"+version.parentMaker+"\n";
    return this.store("commit",strToU8("tree "+tree+"\nparent "+parent+"\nauthor "+signer(version.editor||version.maker)+
      "\ncommitter "+signer(version.editor||version.publisher||version.maker)+"\n\n"+message));
  }
  async correction(parent,files,actor,at,id,name,sha256) {
    const tree=await this.tree(files);
    const signer="@"+actor+" <"+actor+"@makers.invalid> "+Math.floor(Date.parse(at)/1000)+" +0000";
    return this.store("commit",strToU8("tree "+tree+"\nparent "+parent+"\nauthor "+signer+
      "\ncommitter "+signer+"\n\nLibrary edit #"+id+" · "+name+"\n\nPackage SHA-256 "+sha256+"\n"));
  }
  async bundle(base,head) {
    const offset=base.findIndex((v,i)=>v===10 && base[i-1]===10)+1;
    const pack=base.subarray(offset,-20);
    const view=new DataView(pack.buffer,pack.byteOffset,pack.byteLength);
    check(offset>1 && view.getUint32(0)===0x5041434b && view.getUint32(4)===2,
      "Unsupported Git release.",503);
    const entries=[...this.objects.values()].filter(Boolean);
    const header=strToU8("# v2 git bundle\n"+head+" HEAD\n"+head+" refs/heads/main\n\n");
    const out=join([header,pack,...entries,new Uint8Array(20)]);
    new DataView(out.buffer,header.length).setUint32(8,view.getUint32(8)+entries.length);
    out.set(await gitID(out.subarray(header.length,-20)),out.length-20);
    return out;
  }
}

export async function remixBundle(kit,base,versions,asset) {
  const bytes=new Uint8Array(await (await asset(base.git.file)).arrayBuffer());
  check(bytes.length===base.git.bytes && await hash(bytes)===base.git.sha256,"Git release unavailable.",503);
  const manifest=await (await asset(base.history)).json();
  check(manifest.git.head===base.git.head && manifest.sha256===base.sha256,"Wrong Git release.",503);
  // MatterLibrary.json is the catalog snapshot that preceded the source release.
  for(const key of ["git","id","sourceAt","sha256"]) delete manifest[key];
  manifest.events=manifest.events.filter(e=>e.at<=manifest.publishedAt);
  const record=strToU8(JSON.stringify(manifest,null,2)+"\n");
  const history=new History();
  await history.store("blob",record,true);
  for(const original of Object.values(kit.files)) await history.store("blob",original,true);
  let head=base.git.head;
  for(const version of versions) {
    const files=await filesFor(kit,version,base);
    files["MatterLibrary.json"]=record;
    head=await history.commit(head,version,files);
  }
  return history.bundle(bytes,head);
}
