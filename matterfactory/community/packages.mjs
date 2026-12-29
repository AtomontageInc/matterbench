// Public, approved maker snapshots live on the platform. Always re-check
// there, including Git on its second request. No caller-supplied host,
// browser cookies or bearer credentials travel with these requests.
import {check} from "./kit.mjs";

const origin="https://make.virtualmatter.ai/api/v1/packages/publications";
const library="https://library.virtualmatter.ai";
export const isSubmission=id=>Number.isSafeInteger(id) && id>=1500000000 && id<1600000000;

function valid(row) {
  return row && isSubmission(row.id) && row.kind==="native" && row.sourceOnly===true &&
    /^[0-9a-f]{40}$/.test(row.git?.head) && /^[0-9a-f]{64}$/.test(row.sha256) &&
    /^[0-9a-f]{64}$/.test(row.inventory?.sha256) &&
    row.preview?.startsWith(library+"/views/"+row.id) &&
    /^https:\/\/library\.virtualmatter\.ai\/views\/[0-9a-f]{24}\.webp$/.test(row.preview) &&
    /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(row.maker) && row.maker===row.publisher;
}
const get=(suffix,ms=4500)=>fetch(origin+suffix,{
  headers:{"User-Agent":"MatterLibrary/2 (approved releases)"},redirect:"error",cache:"no-store",
  signal:AbortSignal.timeout(ms)
});

export async function published(env) {
  if(env.PACKAGE_IMPORTS!=="enabled")return [];
  const all=[];
  try {
    for(let offset=0;offset<9000;offset+=100){
      const response=await get("?offset="+offset);
      if(!response.ok)return [];
      const data=await response.json();
      if(!Array.isArray(data.recipes)||data.recipes.length>100||!data.recipes.every(valid))return [];
      all.push(...data.recipes);
      if(!data.more)return all;
    }
  } catch { /* The curated collection still works during an outage. */ }
  return [];
}

export async function approved(env,id){
  if(env.PACKAGE_IMPORTS!=="enabled"||!isSubmission(id))return null;
  const r=await get("/"+id+"/record");
  if(!r.ok)return null;
  const row=await r.json();
  return row?.id===id && valid(row)?row:null;
}

export function installs(env,items,hidden) {
  if(env.PACKAGE_IMPORTS!=="enabled")return null;
  // Only release pins that passed an actual starter test get a Try button.
  const tried=new Set(String(env.PACKAGE_TRIES||"").split(","));
  const table={};
  for(const row of items){
    if(hidden.has(row.id)||!row.inventory||!(/^[a-f0-9]{40}$/.test(row.git?.head)))continue;
    table[row.id]={release:row.git.head,try:row.kind==="study" && tried.has(row.id+"@"+row.git.head)};
  }
  return table;
}

export async function publishedResponse(env,id,kind) {
  check(env.PACKAGE_IMPORTS==="enabled"&&isSubmission(id)&&
    ["archive","preview","history","inventory","bundle"].includes(kind),"Package unavailable.",404);
  const response=await get("/"+id+"/"+kind,30000);
  if(!response.ok)return null;
  return response.body;
}
