// The Virtual Matter platform is the only balance authority. A fixed per-copy
// capability links a confirmed quote with a single durable grant. An unsigned
// browser response can never establish that a transfer was made.
import {check,Problem} from "./kit.mjs";
import {now,stamp} from "./store.mjs";
import {begin} from "./auth.mjs";
const grants="https://make.virtualmatter.ai/api/v1/library/";

// Called exclusively by the platform with a server-to-server capability in the
// request body. It never accepts a caller-selected account, price or asset.
export function quote(db,code) {
  check(typeof code==="string" && /^[a-f0-9]{64}$/.test(code),"Missing quote.",404);
  const x=db.one("SELECT * FROM checkout WHERE code=? AND copy IS NULL AND until>?",code,now());
  check(x,"This quote expired.",404);
  check(!db.hidden().has(x.source),"Asset unavailable.",404);
  const source=JSON.parse(x.snapshot);
  return {buyer:x.owner,seller:source.owner,source:x.source,version:x.version,
    root:source.root,root_digest:source.rootSha,fee:x.fee,amount:x.amount,expires:x.until};
}
async function request(path,body,access) {
  try {
    const headers={"Content-Type":"application/json","User-Agent":"MatterLibrary/1.1 (+https://library.virtualmatter.ai/)"};
    if (access) headers.Authorization="Bearer "+access;
    const r=await fetch(grants+path,{method:"POST",headers,redirect:"manual",signal:AbortSignal.timeout(18000),
      body:JSON.stringify(body)});
    if (r.status===402) throw new Problem(402,"Not enough credits. No copy was made.");
    if (r.status===404 && path==="receipt") return null;
    check(r.ok,"The payment couldn’t be confirmed. Refresh your copies before retrying.",503);
    return await r.json();
  } catch (e) {
    if (e instanceof Problem) throw e;
    throw new Problem(503,"Payment status unknown. Refresh your copies to check for a receipt.");
  }
}
function fulfill(db,user,row,receipt) {
  check(receipt && receipt.granted===true && receipt.amount===row.amount &&
    receipt.source===row.source && receipt.version===row.version,"Payment not verified.",503);
  return db.atomic(()=>{
    const current=db.one("SELECT copy FROM checkout WHERE code=?",row.code);
    if (current.copy) return {copy:{id:current.copy}};
    const source=JSON.parse(row.snapshot);
    const copy=db.draft(user,source,source.settings,row.nonce);
    db.run("UPDATE checkout SET copy=? WHERE code=?",copy.id,row.code);
    return {copy};
  });
}
export async function finishPayment(db,user,code,access) {
  const x=db.one("SELECT * FROM checkout WHERE code=? AND owner=?",code,user.uid);
  check(x,"Approve with the same account that requested the copy.",403);
  if (x.copy) return {copy:{id:x.copy}};
  check(!db.hidden().has(x.source),"Asset unavailable.",404);
  const receipt=await request("purchase",{code,source:x.source,version:x.version,amount:x.amount},access);
  return fulfill(db,user,x,receipt);
}
export async function resume(db,user) {
  const pending=db.rows("SELECT * FROM checkout WHERE owner=? AND copy IS NULL ORDER BY until LIMIT 5",user.uid);
  for (const x of pending) {
    const receipt=await request("receipt",{code:x.code});
    if (receipt) fulfill(db,user,x,receipt);
    else if(x.until<now()-3600) db.run("DELETE FROM checkout WHERE code=? AND copy IS NULL", x.code);
  }
  return {ok:true,at:stamp()};
}
export async function confirmPayment(db,req,headers,user,invoice) {
  const x=db.one("SELECT * FROM checkout WHERE code=? AND owner=?",invoice,user.uid);
  check(x && x.until>now(),"Quote expired. Refresh your copies.",409);
  return begin(db,req,headers,invoice);
}
