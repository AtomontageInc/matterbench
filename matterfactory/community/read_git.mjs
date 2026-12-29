// Read-only smart HTTP for a public, single-branch release. Advertise the
// reviewed bundle's HEAD and return its existing complete pack. Git still
// verifies the pack and every object. No Git process, user input paths,
// object lookup by arbitrary ID, private refs or push service are needed.
import {isSubmission} from "./packages.mjs";
import {firstRemix} from "./store.mjs";

const encode = new TextEncoder();
const decode = new TextDecoder();
const packet = text => (text.length+4).toString(16).padStart(4,"0")+text;
const headers = type => ({
  "Content-Type":type,
  "Cache-Control":"no-store",
  "X-Content-Type-Options":"nosniff",
  "Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'"
});
const reject = status=>new Response("Read-only public Git releases.\n",{status,headers:headers("text/plain")});

async function requestPackets(request) {
  const max=128*1024;
  if (!request.body || Number(request.headers.get("content-length"))>max) return null;
  let input=request.body;
  const encoding=request.headers.get("content-encoding");
  if (encoding==="gzip") input=input.pipeThrough(new DecompressionStream("gzip"));
  else if (encoding && encoding!=="identity") return null;
  const reader=input.getReader();
  let data="";
  for(;;) {
    const {value,done}=await reader.read();
    if (done) break;
    if (data.length+value.length>max) { await reader.cancel(); return null; }
    data+=decode.decode(value);
  }
  if (!/^[\x20-\x7e\n]*$/.test(data)) return null;
  const lines=[];
  for(let pos=0;pos<data.length;) {
    const prefix=data.slice(pos,pos+4);
    if (!/^[0-9a-f]{4}$/i.test(prefix)) return null;
    const length=parseInt(prefix,16);
    if (length===0) {pos+=4;continue;}
    if(length<=4 || pos+length>data.length || lines.length>2000) return null;
    lines.push(data.slice(pos+4,pos+length).trimEnd());
    pos+=length;
  }
  return lines;
}

export async function readGit(req,env,uri) {
  const route=/^\/git\/([1-9]\d{0,14})\.git\/(info\/refs|git-upload-pack)$/.exec(uri.pathname);
  const service=uri.searchParams.get("service");
  if (service==="git-receive-pack" || uri.pathname.endsWith("/git-receive-pack")) return reject(403);
  if (!route || (route[2]==="info/refs" && !service)) {
    if (!["GET","HEAD"].includes(req.method)) return reject(405);
    return env.ASSETS.fetch(req);
  }
  const advertise=route[2]==="info/refs";
  if(advertise && (service!=="git-upload-pack" || req.method!=="GET")) return reject(403);
  if(!advertise && (req.method!=="POST" ||
    req.headers.get("content-type")!=="application/x-git-upload-pack-request")) return reject(405);
  const assetID=route[1], domain="https://library.virtualmatter.ai";
  let source;
  if (Number(assetID)>=firstRemix && !isSubmission(Number(assetID))) {
    if (env.REMIXES!=="enabled") return reject(404);
    // Always use an anonymous request. The object's ordinary download gate
    // is checked again for the pack, even if discovery just succeeded.
    const instance=env.COMMUNITY.get(env.COMMUNITY.idFromName("library-v1"));
    source=await instance.fetch(new Request(domain+"/community/items/"+assetID+"/git"));
  } else {
    source=await env.ASSETS.fetch(new Request(domain+"/api/v1/git/"+assetID+".bundle"));
  }
  if(!source.ok) return reject([403,404].includes(source.status) ? 404 : source.status);
  const bytes=new Uint8Array(await source.arrayBuffer());
  const descriptor=/^# v2 git bundle\n([a-f0-9]{40}) HEAD\n\1 refs\/heads\/main\n\n(?=PACK)/.exec(
    decode.decode(bytes.subarray(0,200)));
  if (!descriptor) return reject(503);
  const id=descriptor[1];
  if (advertise) {
    const refs=packet("# service=git-upload-pack\n")+"0000"+
      packet(id+" HEAD\0multi_ack_detailed ofs-delta symref=HEAD:refs/heads/main object-format=sha1\n")+
      packet(id+" refs/heads/main\n")+"0000";
    return new Response(refs,{headers:headers("application/x-git-upload-pack-advertisement")});
  }
  const lines=await requestPackets(req).catch(()=>null);
  if (!lines || !lines[0]?.startsWith("want ") ||
      lines.some(s=>!(s==="want "+id || s.startsWith("want "+id+" ") ||
        /^have [a-f0-9]{40}$/.test(s) || s==="done"))) return reject(400);
  const answer=headers("application/x-git-upload-pack-result");
  // A full release pack is cheap and independent of every client-side object.
  const nak=packet("NAK\n");
  if (lines.at(-1)!=="done") return new Response(nak,{headers:answer});
  const pack=bytes.subarray(descriptor[0].length);
  const body=new Uint8Array(nak.length+pack.length);
  body.set(encode.encode(nak));
  body.set(pack,nak.length);
  return new Response(body,{headers:answer});
}
