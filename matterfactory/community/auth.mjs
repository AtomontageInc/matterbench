// Device sign-in uses the same public client and /me policy as Virtual Matter.
// Only a random Library session cookie is issued. No VM bearer, refresh token,
// email, Keycloak subject or administrator credential goes to the browser.
import {hash, check, Problem} from "./kit.mjs";
import {now} from "./store.mjs";

const REALM="https://auth.atomontage.app/auth/realms/Atomontage";
const OIDC=REALM+"/protocol/openid-connect";
const CLIENT="virtualmatter-platform";
const VM="https://make.virtualmatter.ai/api/v1";
export const sessionName="__Host-ml-session";
const challengeName="__Host-ml-login";
const sessionTime=3600;
const agentTime=86400;

export const random=()=>Array.from(crypto.getRandomValues(new Uint8Array(32)),b=>b.toString(16).padStart(2,"0")).join("");
function set(headers,name,value,ttl) {
  headers.append("Set-Cookie",name+"="+value+"; Max-Age="+ttl+"; HttpOnly; Secure; SameSite=Strict; Path=/");
}
export function cookie(req,name) {
  const part=(req.headers.get("Cookie")||"").split(/;\s*/).find(x=>x.startsWith(name+"="));
  const key=part?.slice(name.length+1);
  return /^[a-f0-9]{64}$/.test(key||"") ? key : "";
}
async function provider(url,opts) {
  let res,data;
  try {
    res=await fetch(url,{...opts,headers:{"User-Agent":"MatterLibrary/1.1 (+https://library.virtualmatter.ai/)",...opts.headers},redirect:"manual",signal:AbortSignal.timeout(12000)});
    data=await res.json();
  } catch {
    throw new Problem(503,"Virtual Matter sign-in is unavailable. Try again shortly.");
  }
  return {ok:res.ok,status:res.status,data};
}
function post(where,params) {
  return provider(OIDC+where,{method:"POST",
    headers:{"Content-Type":"application/x-www-form-urlencoded"},
    body:new URLSearchParams({client_id:CLIENT,...params}).toString()});
}
export async function identity(db,req) {
  const agent=req.headers.get("Authorization");
  const key=agent ? /^Bearer mlc_([0-9a-f]{64})$/.exec(agent)?.[1] : cookie(req,sessionName);
  const digest=key ? await hash(key) : "";
  const user=digest ? db.signedIn(digest,!!agent) : null;
  if (agent) check(user?.role==="agent","The agent key is invalid or expired.",401);
  return {user,digest};
}

export async function begin(db,req,headers,invoice=null) {
  const old=cookie(req,challengeName);
  if (old) db.run("DELETE FROM pending WHERE digest=?",await hash(old));
  const auth=await post("/auth/device",{scope:"openid"});
  const data=auth.data;
  check(auth.ok && data.verification_uri===REALM+"/device" &&
    /^[A-Za-z0-9-]{4,16}$/.test(data.user_code) && typeof data.device_code==="string" &&
    data.device_code && Number.isInteger(data.expires_in) && data.expires_in>0,
    "Virtual Matter could not start sign-in. Please try later.",503);
  const key=random(), life=Math.min(600,data.expires_in);
  const wait=Math.max(5,Number(data.interval)||5);
  db.run("INSERT INTO pending VALUES(?,?,?,?,?,?)",await hash(key),data.device_code,now()+wait,
    wait,now()+life,invoice);
  set(headers,challengeName,key,life);
  return {code:data.user_code,url:REALM+"/device?user_code="+encodeURIComponent(data.user_code),
    wait,expires:now()+life};
}

export async function poll(db,req,headers,finish) {
  const key=await hash(cookie(req,challengeName));
  const item=db.one("SELECT * FROM pending WHERE digest=? AND expires>?",key,now());
  check(item,"Sign-in expired. Start again.",401);
  if (item.next>now()) return {wait:item.next-now()};
  db.run("UPDATE pending SET next=? WHERE digest=?",now()+item.wait,key);
  const result=await post("/token",{
      grant_type:"urn:ietf:params:oauth:grant-type:device_code",device_code:item.code});
  if (!result.ok && ["slow_down","authorization_pending"].includes(result.data.error)) {
    const wait=item.wait+(result.data.error==="slow_down"?5:0);
    db.run("UPDATE pending SET next=?,wait=? WHERE digest=?",now()+wait,wait,key);
    return {wait};
  }
  check(db.one("DELETE FROM pending WHERE digest=? AND expires>? RETURNING digest",key,now()),
    "Sign-in cancelled or expired.",401);
  set(headers,challengeName,"",0);
  check(result.ok && typeof result.data.access_token==="string","Sign-in was not approved.",401);
  const access=result.data.access_token;
  const me=await provider(VM+"/me",{headers:{Authorization:"Bearer "+access}});
  const profile=me.data;
  check(me.ok && profile.provisioning_status==="active" && profile.disabled===false &&
    profile.age_confirmed===true && profile.age_refused===false &&
    typeof profile.id==="string" && /^[a-f0-9-]{36}$/.test(profile.id) &&
    typeof profile.handle==="string" && profile.handle.length<=40 &&
    /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(profile.handle) && (profile.handle!=="virtualmatter" || profile.is_admin===true),
    "Finish account setup at make.virtualmatter.ai, then sign in again.",403);
  const role=profile.is_admin===true ? "admin" : "maker";
  const user={uid:profile.id,handle:profile.handle,role};
  if (item.invoice) return finish(item.invoice,user,access);
  const token=random();
  const old=cookie(req,sessionName);
  if (old) db.run("DELETE FROM session WHERE digest=?",await hash(old));
  // A privileged session cannot outlive the access token we verified.
  const lifetime=role==="admin" ? Math.min(900,
    Number.isInteger(result.data.expires_in) ? result.data.expires_in : 900) : sessionTime;
  check(lifetime>0,"Sign in again to verify your account.",401);
  db.signIn(await hash(token),user.uid,user.handle,role,lifetime);
  set(headers,sessionName,token,lifetime);
  return {account:db.publicUser({...user,expires:now()+lifetime})};
}

export async function clearLogin(db,req,headers,logout) {
  db.run("DELETE FROM pending WHERE digest=?",await hash(cookie(req,challengeName)));
  set(headers,challengeName,"",0);
  if (logout) {
    db.run("DELETE FROM session WHERE digest=?",await hash(cookie(req,sessionName)));
    set(headers,sessionName,"",0);
  }
  return {ok:true};
}
export async function agentKey(db,user,create) {
  const raw=random(), key=await hash(raw);
  db.atomic(()=>{
    db.run("DELETE FROM session WHERE uid=? AND role='agent'",user.uid);
    if (create) db.run("INSERT INTO session VALUES(?,?,?,?)",key,user.uid,"agent",now()+agentTime);
  });
  return create ? {token:"mlc_"+raw,expires:now()+agentTime} : {ok:true};
}
