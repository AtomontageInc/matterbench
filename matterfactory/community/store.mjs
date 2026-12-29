import {check, text, normalized, changes, build} from "./kit.mjs";

// A synchronous SQLite transaction is the boundary for each mutation. No
// identity or content provided by a client can replace a verified account.
const schema = `
CREATE TABLE IF NOT EXISTS library_action (
  seq INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, actor TEXT NOT NULL,
  at TEXT NOT NULL, action TEXT NOT NULL, count INTEGER NOT NULL,
  nonce TEXT NOT NULL, request TEXT NOT NULL, UNIQUE(uid,nonce)
);
CREATE TABLE IF NOT EXISTS library_event (
  asset INTEGER NOT NULL, seq INTEGER NOT NULL, delta TEXT NOT NULL, PRIMARY KEY(asset,seq)
);
CREATE TABLE IF NOT EXISTS library_override (
  asset INTEGER PRIMARY KEY, hidden INTEGER NOT NULL, metadata TEXT NOT NULL,
  edition TEXT, seq INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS library_file (
  asset INTEGER NOT NULL, path TEXT NOT NULL, seq INTEGER NOT NULL, content BLOB NOT NULL,
  PRIMARY KEY(asset,path,seq)
);
CREATE TABLE IF NOT EXISTS library_object (
  asset INTEGER NOT NULL, oid TEXT NOT NULL, packed BLOB NOT NULL, PRIMARY KEY(asset,oid)
);
CREATE TABLE IF NOT EXISTS person (
  uid TEXT PRIMARY KEY, handle TEXT NOT NULL, seen INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS catalog_maker (
  handle TEXT PRIMARY KEY, uid TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS session (
  digest TEXT PRIMARY KEY, uid TEXT NOT NULL, role TEXT NOT NULL, expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS expiry ON session(expires);
CREATE TABLE IF NOT EXISTS pending (
  digest TEXT PRIMARY KEY, code TEXT NOT NULL, next INTEGER NOT NULL, wait INTEGER NOT NULL,
  expires INTEGER NOT NULL, invoice TEXT
);
CREATE TABLE IF NOT EXISTS limits (
  bucket TEXT PRIMARY KEY, uses INTEGER NOT NULL, expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS limits_expiry ON limits(expires);
CREATE TABLE IF NOT EXISTS vote (
  asset INTEGER NOT NULL, uid TEXT NOT NULL, stars INTEGER NOT NULL CHECK(stars BETWEEN 0 AND 5),
  PRIMARY KEY(asset,uid)
);
CREATE TABLE IF NOT EXISTS comment (
  id INTEGER PRIMARY KEY AUTOINCREMENT, asset INTEGER NOT NULL, uid TEXT NOT NULL,
  handle TEXT NOT NULL, agent INTEGER NOT NULL, kind TEXT NOT NULL,
  body TEXT NOT NULL, at TEXT NOT NULL, nonce TEXT NOT NULL, UNIQUE(uid,nonce)
);
CREATE INDEX IF NOT EXISTS comment_page ON comment(asset,id DESC);
CREATE TABLE IF NOT EXISTS item (
  id INTEGER PRIMARY KEY, root INTEGER NOT NULL, owner TEXT NOT NULL,
  maker TEXT NOT NULL, parent INTEGER NOT NULL, parentRev INTEGER NOT NULL, rootSha TEXT NOT NULL,
  created TEXT NOT NULL, published TEXT, floor INTEGER NOT NULL, rev INTEGER NOT NULL,
  nonce TEXT NOT NULL, UNIQUE(owner,nonce)
);
CREATE INDEX IF NOT EXISTS owner_index ON item(owner);
CREATE INDEX IF NOT EXISTS root_index ON item(root,id);
CREATE TABLE IF NOT EXISTS revision (
  asset INTEGER NOT NULL, rev INTEGER NOT NULL, actor TEXT NOT NULL, at TEXT NOT NULL,
  action TEXT NOT NULL, published INTEGER NOT NULL, name TEXT NOT NULL, description TEXT NOT NULL,
  mode TEXT NOT NULL, price INTEGER NOT NULL, settings TEXT NOT NULL, delta TEXT NOT NULL,
  PRIMARY KEY(asset, rev)
);
CREATE TABLE IF NOT EXISTS checkout (
  code TEXT PRIMARY KEY, owner TEXT NOT NULL, nonce TEXT NOT NULL, source INTEGER NOT NULL,
  version INTEGER NOT NULL, amount INTEGER NOT NULL, fee INTEGER NOT NULL, until INTEGER NOT NULL,
  snapshot TEXT NOT NULL, copy INTEGER, UNIQUE(owner,nonce)
);`;

export const firstRemix = 1000001;
export const stamp = () => new Date().toISOString();
export const now = () => Math.floor(Date.now()/1000);
export const positive = n => Number.isSafeInteger(n) && n > 0;
export const goodAmount = n => Number.isSafeInteger(n) && n >= 0 && n <= 1000000;
export function nonce(value) {
  check(typeof value === "string" && /^[a-zA-Z0-9_-]{20,72}$/.test(value), "Missing operation ID.");
  return value;
}
const current = "SELECT i.*,r.actor,r.name,r.description,r.mode,r.price,r.settings,r.at FROM item i JOIN revision r ON r.asset=i.id AND i.rev=r.rev ";
const obj = row => row && {...row, settings:JSON.parse(row.settings)};
const card = row => ({
  id:row.id,parent:row.parent,parentRev:row.parentRev,root:row.root,maker:row.maker,
  publisher:row.published ? (row.owner ? row.maker : row.actor) : null,rev:row.rev, name:row.name,description:row.description,
  mode:row.mode,price:row.price,at:row.at,publishedAt:row.published,created:row.created,
  floor:row.floor
});

export function terms(mode, price, floor = 0) {
  check(["closed","free","tip","required"].includes(mode) && goodAmount(price), "Choose valid remix terms.");
  if (mode === "required" || mode === "tip") check(price > 0, "Enter a positive number of credits.");
  else check(price === 0, "Remove the price for this setting.");
  check(!floor || mode === "closed" || (mode === "required" && price >= floor),
    "This asset inherits a minimum price of " + floor + " credits.");
  return {mode,price};
}

export class Store {
  constructor(storage) {
    this.storage = storage;
    this.sql = storage.sql;
    this.sql.exec(schema);
  }
  one(query,...params) {return this.sql.exec(query,...params).toArray()[0];}
  rows(query,...params) {return this.sql.exec(query,...params).toArray();}
  run(query,...params) {this.sql.exec(query,...params);}
  atomic(fn) {return this.storage.transactionSync(fn);}
  cleanup() {
    this.run("DELETE FROM limits WHERE expires<=?", now());
    this.run("DELETE FROM pending WHERE expires<=?", now());
    this.run("DELETE FROM session WHERE expires<=?", now());
    this.run("DELETE FROM person WHERE seen<? AND NOT EXISTS (SELECT 1 FROM session WHERE session.uid=person.uid)",now()-86400);
  }
  throttle(key,max,seconds) {
    const row = this.one(`INSERT INTO limits VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET
      uses=CASE WHEN expires<=? THEN 1 ELSE uses+1 END,
      expires=CASE WHEN expires<=? THEN excluded.expires ELSE expires END RETURNING uses`,
      key,now()+seconds,now(),now());
    check(row.uses<=max, "Too many requests. Try again shortly.",429);
  }
  signedIn(key,agent) {
    const row=this.one("SELECT s.uid,s.role,p.handle,s.expires FROM session s JOIN person p ON s.uid=p.uid WHERE s.digest=? AND expires>?",key,now());
    if (!row || (row.role==="agent") !== agent) return null;
    return {uid:row.uid,handle:row.handle,role:row.role,expires:row.expires};
  }
  signIn(key,uid,handle,role,duration) {
    this.atomic(()=>{
      if (role!=="admin") this.run("DELETE FROM session WHERE uid=? AND role='admin'",uid);
      this.run("INSERT OR REPLACE INTO person VALUES(?,?,?)",uid,handle,now());
      this.run("INSERT INTO session VALUES(?,?,?,?)",key,uid,role,now()+duration);
    });
  }
  publicUser(user) {
    if (!user) return null;
    return {handle:user.handle,role:user.role,expires:user.expires,
      agentUntil:this.one("SELECT expires FROM session WHERE role='agent' AND uid=? AND expires>?",user.uid,now())?.expires || null};
  }
  originalOwner(user,base) {
    // A public release names the canonical Virtual Matter maker. Pin its first
    // verified subject so reassignment of a handle never transfers the work.
    if (!user || !base || !["maker","admin"].includes(user.role) ||
        base.maker==="virtualmatter" || base.maker!==user.handle) return false;
    const known=this.one("SELECT uid FROM catalog_maker WHERE handle=?",base.maker);
    if (known) return known.uid===user.uid;
    this.run("INSERT OR IGNORE INTO catalog_maker VALUES(?,?)",base.maker,user.uid);
    return this.one("SELECT uid FROM catalog_maker WHERE handle=?",base.maker)?.uid===user.uid;
  }
  // Removing a root or a remix temporarily hides its dependent editions. A
  // second, independent removal is not undone by restoring an ancestor.
  hidden() {
    return new Set(this.rows(`WITH RECURSIVE removed(id) AS (
      SELECT asset FROM library_override WHERE hidden=1
      UNION SELECT item.id FROM item JOIN removed ON item.parent=removed.id
    ) SELECT id FROM removed`).map(row=>row.id));
  }
  publications() {
    return this.rows(current+"WHERE i.published IS NOT NULL ORDER BY r.at DESC").map(card);
  }
  summary(user,catalog) {
    const hidden=this.hidden();
    const available=row=>!hidden.has(row.id);
    const counts = {};
    for (const r of this.rows("SELECT asset,COUNT(*) n,SUM(stars) total FROM vote GROUP BY asset"))
      counts[r.asset]={count:r.n,total:r.total,comments:0};
    for (const r of this.rows("SELECT asset,COUNT(*) n FROM comment GROUP BY asset"))
      (counts[r.asset] ||= {count:0,total:0}).comments=r.n;
    for (const id of hidden) delete counts[id];
    const items = this.publications().filter(available).slice(0,2000);
    const mine = user ? this.rows(current+"WHERE i.owner=? ORDER BY r.at DESC",user.uid).map(card).filter(available) : [];
    const releases=user && catalog ? [...catalog.values()].filter(r=>r.maker===user.handle && available(r)) : [];
    const originals=this.originalOwner(user,releases[0]) ? releases.map(r=>r.id) : [];
    return {account:this.publicUser(user),counts,items,mine,originals};
  }
  feedback(id,user,cursor) {
    const vote=this.one("SELECT COUNT(*) count,coalesce(SUM(stars),0) total FROM vote WHERE asset=?",id);
    const mine=user && this.one("SELECT stars FROM vote WHERE asset=? AND uid=?",id,user.uid);
    const count=this.one("SELECT COUNT(*) n FROM comment WHERE asset=?",id).n;
    const messages=this.rows("SELECT id,uid,handle,agent,kind,body,at FROM comment WHERE asset=? AND id<? ORDER BY id DESC LIMIT 26",id,cursor || Number.MAX_SAFE_INTEGER);
    return { ...vote, yours:mine?.stars ?? null, comments:count,
      messages:messages.slice(0,25).map(({uid,...m})=>({...m,agent:!!m.agent,own:uid===user?.uid})),
      next:messages.length>25 ? messages[24].id : null };
  }
  rate(id,user,value) {
    check(value===null || (Number.isInteger(value) && value>=0 && value<=5), "Choose 0 to 5 stars.");
    if (value===null) this.run("DELETE FROM vote WHERE uid=? AND asset=?",user.uid,id);
    else this.run("INSERT OR REPLACE INTO vote VALUES(?,?,?)",id,user.uid,value);
  }
  comment(id,user,input) {
    const kind=input.kind;
    check(["note","worked","problem"].includes(kind), "Choose a feedback type.");
    const body=text(input.text,1500,true);
    const key=nonce(input.nonce);
    const old=this.one("SELECT id,asset,kind,body FROM comment WHERE uid=? AND nonce=?",user.uid,key);
    if (old) {
      check(old.asset===id && old.kind===kind && old.body===body,"Operation ID already used.",409);
      return old.id;
    }
    this.throttle("post/"+user.uid,8,60);
    this.throttle("day/"+user.uid,100,86400);
    this.run("INSERT INTO comment(asset,uid,handle,agent,kind,body,at,nonce) VALUES(?,?,?,?,?,?,?,?)",
      id,user.uid,user.handle,Number(user.role==="agent"),kind,body,stamp(),key);
    return this.one("SELECT last_insert_rowid() id").id;
  }
  remove(id,user,post) {
    check(positive(post),"Choose a comment.");
    const target=this.one("SELECT uid FROM comment WHERE asset=? AND id=?",id,post);
    check(target && (target.uid===user.uid || user.role==="admin"),"Only the author or a moderator can remove this comment.",403);
    this.run("DELETE FROM comment WHERE asset=? AND id=?",id,post);
  }
  resolve(id, catalog, user) {
    check(!this.hidden().has(id),"Asset unavailable.",404);
    const base=catalog.get(id);
    if (base) return {
      ...base,root:id,rootSha:base.sha256,rev:0,floor:0,owner:null,mode:base.kind==="native" ? "closed" : base.mode||"free",price:base.price||0,
      parent:null,parentRev:null,at:base.sourceAt,created:base.publishedAt,published:base.publishedAt,actor:base.publisher
    };
    const row=obj(this.one(current+"WHERE i.id=?",id));
    check(row && (row.published || row.owner===user?.uid), "Asset unavailable.",404);
    check(catalog.get(row.root)?.sha256===row.rootSha, "The original source release is unavailable.",409);
    return row;
  }
  canDownload(row,user) {
    return row.rev===0 || row.owner===user?.uid || (row.published && ["free","tip"].includes(row.mode));
  }
  lineage(root,user) {
    // The fork itself is public on explicit confirmation. Working titles,
    // settings and draft revisions are private until the maker publishes.
    const tree = [], hidden=this.hidden();
    for (const r of this.rows(`SELECT i.id,i.parent,i.parentRev,i.owner,i.maker,i.created,i.published AS first,
      r.rev,r.actor,r.at,r.action,r.published,r.name,r.mode,r.delta,latest.mode AS access,
      prior.mode AS previousMode
      FROM item i JOIN revision r ON i.id=r.asset JOIN revision latest ON latest.asset=i.id AND latest.rev=i.rev
      LEFT JOIN revision prior ON prior.asset=r.asset AND prior.rev=r.rev-1 AND prior.published=1
      WHERE i.root=? AND (r.rev=1 OR r.published=1 OR i.owner=?) ORDER BY r.at,i.id,r.rev`,root,user?.uid || "")) {
      if (hidden.has(r.id)) continue;
      const own = r.owner===user?.uid;
      const visible = own || !!r.published;
      // A change has two sides. Reopening a protected recipe must not reveal
      // its earlier closed or paid values through the "before" side.
      const isolated = !own && [r.mode,r.previousMode,r.access].some(mode=>mode==="closed" || mode==="required");
      let delta=visible ? JSON.parse(r.delta) : [];
      if (own && r.action==="publish" && r.rev>2) {
        // Only the owner sees drafts. Their timeline compares consecutive
        // edits while the public one compares against the original fork.
        const [before,after]=this.rows("SELECT * FROM revision WHERE asset=? AND rev IN (?,?) ORDER BY rev",r.id,r.rev-1,r.rev);
        delta=changes(obj(before),obj(after));
      }
      tree.push({id:r.id,rev:r.rev,parent:r.parent,parentRev:r.parentRev,
        maker:r.maker,actor:r.actor,at:r.at,action:r.action,available:!!r.first || own,
        name:visible ? r.name : null,published:!!r.published,
        delta:isolated ? delta.map(({key})=>({key,hidden:true})) : delta});
    }
    return tree;
  }
  parentInfo(row,base) {
    if (!row.parent) return {};
    if (row.parent===base.id) return {parentMaker:base.maker,parentName:base.name};
    const parent=this.one("SELECT i.maker,r.name FROM item i JOIN revision r ON i.id=r.asset WHERE i.id=? AND r.rev=? AND r.published=1",row.parent,row.parentRev);
    check(parent,"The parent edition is unavailable.",409);
    return {parentMaker:parent.maker,parentName:parent.name};
  }
  credited(row,base) {return {...cardWithSettings(row),...this.parentInfo(row,base)};}
  exportRevisions(row,base) {
    // Include only previously released, freely downloadable snapshots and the
    // requested edition. Never put earlier drafts in a file someone may push.
    const versions=[];
    let currentRow=row;
    // Never discard earlier parents to fit an export. A rolling window would
    // change the commit IDs of every later edit and break git fetch.
    const maxVersions=1024;
    while (currentRow) {
      const earlier=this.rows("SELECT * FROM revision WHERE asset=? AND rev<=? AND (rev=? OR (published=1 AND mode IN ('free','tip'))) ORDER BY rev DESC LIMIT ?",
        currentRow.id,currentRow.rev,currentRow.rev,maxVersions+1-versions.length);
      check(versions.length+earlier.length<=maxVersions,"This history is too large for a Git download. The full timeline and ZIP are available.",413);
      for (const rev of earlier) {
        versions.push({...this.credited({...currentRow,...obj(rev),published:rev.published ? currentRow.published : null},base),
          editor:rev.actor});
      }
      if (currentRow.parent===base.id) break;
      const parent=obj(this.one(current+"WHERE i.id=?",currentRow.parent));
      if (!parent || !this.canDownload(parent,null)) break;
      const released=obj(this.one("SELECT * FROM revision WHERE asset=? AND rev=? AND published=1 AND mode IN ('free','tip')",parent.id,currentRow.parentRev));
      currentRow=released ? {...parent,...released,published:parent.published} : null;
    }
    return versions.reverse();
  }
  detail(row, user, kit, cursor, catalog) {
    const owner=row.owner===user?.uid;
    return {
      account:this.publicUser(user),item:{...card(row),...this.parentInfo(row,catalog.get(row.root))},mine:owner,
      ownsOriginal:row.rev===0 && this.originalOwner(user,catalog.get(row.root)),
      allowed:owner ? kit.allowed : null, settings:owner ? row.settings : null,
      downloadable:!!this.canDownload(row,user), tree:this.lineage(row.root,user),
      feedback:this.feedback(row.id,user,cursor)
    };
  }
  revision(row, user, action, delta) {
    this.run("INSERT INTO revision VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",row.id,row.rev,user.handle,row.at,
      action,Number(!!row.published),row.name,row.description,row.mode,row.price,JSON.stringify(row.settings),JSON.stringify(delta));
  }
  draft(user, source, values, key) {
    const id=this.one("SELECT coalesce(MAX(id)+1,?) n FROM item",firstRemix).n;
    check(id<1500000000,"Remix slots are temporarily full.",503);
    const floor=source.mode==="required" ? Math.max(source.floor,source.price) : source.floor;
    const at=stamp();
    const row={...source,id,parent:source.id,parentRev:source.rev,published:null,rev:1,at,
      owner:user.uid,maker:user.handle,actor:user.handle,created:at,settings:values,
      mode:floor ? "required" : "free",price:floor,floor};
    this.run("INSERT INTO item VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",id,row.root,user.uid,user.handle,
      source.id,source.rev,source.rootSha,at,null,floor,1,key);
    this.revision(row,user,"fork",[]);
    return card(row);
  }
  fork(user, id, catalog, kit, input, checkoutCode = "") {
    check(input.confirm===true,"Confirm the public attribution before making a copy.");
    const key=nonce(input.nonce);
    const old=this.one(current+"WHERE i.owner=? AND i.nonce=?",user.uid,key);
    if (old) {
      check(old.parent===id,"Operation ID already used.",409);
      return {copy:card(old)};
    }
    const source=this.resolve(id,catalog,user);
    check(source.rev===input.rev,"This edition changed. Review it again.",409);
    check(source.published,"Publish the original first.",403);
    const own=source.owner===user.uid;
    check(own || source.mode!=="closed","The maker has disabled remixes.",403);
    const amount=input.amount;
    check(goodAmount(amount),"Enter a whole number of credits up to 1,000,000.");
    if (own || source.mode==="free") check(!amount,"No payment is due for this copy.");
    const fee=own || source.mode!=="required" ? 0 : source.price;
    check(amount>=fee,"The minimum price is " + fee + " credits.",402);
    const settings=source.settings || kit.settings;
    const pending=this.one("SELECT code,amount,source,version,until FROM checkout WHERE owner=? AND nonce=?",user.uid,key);
    if (pending) {
      check(pending.source===id && pending.amount===amount && pending.version===source.rev,"This checkout changed.",409);
      return {invoice:pending.code};
    }
    this.throttle("copy/"+user.uid,40,3600);
    if(amount) check(this.one("SELECT COUNT(*) n FROM checkout WHERE owner=? AND copy IS NULL AND until>?", user.uid, now()).n<5,"Finish an existing checkout first.",429);
    if (!amount) return {copy:this.atomic(()=>this.draft(user,source,settings,key))};
    check(checkoutCode,"Credit transfers are unavailable. No charge or copy was made.",503);
    this.run("INSERT INTO checkout VALUES(?,?,?,?,?,?,?,?,?,NULL)",checkoutCode,user.uid,key,id,source.rev,
      amount,fee,now()+600,JSON.stringify({...source,settings}));
    return {invoice:checkoutCode};
  }
  async save(user, id, catalog, kit, input, moderate=null) {
    const old=this.resolve(id,catalog,user);
    const override=moderate && user.role==="admin" && old.owner && old.published;
    check(override || old.owner===user.uid,"Only the maker can edit this asset.",403);
    if (override) check(input.mode===old.mode && input.price===old.price,
      "Only the maker can change remix terms.",403);
    check(old.rev===input.rev,"Your copy changed. Reopen it before saving.",409);
    check(typeof input.publish==="boolean" && (input.publish || !old.published),"Publish a new revision explicitly.");
    const next={...old,name:text(input.name,54),description:text(input.description,320),
      settings:normalized(input.settings,kit),...terms(input.mode,input.price,old.floor),actor:user.handle,
      rev:old.rev+1,at:stamp()};
    next.published=old.published || (input.publish ? next.at : null);
    const delta=changes(old,next);
    check(delta.length>0 || (input.publish && !old.published), "No changes yet.");
    // Refuse to save a revision that cannot produce an editable source kit.
    await build(kit, cardWithSettings(next), catalog.get(next.root));
    return this.atomic(()=>{
      const previous=this.resolve(id,catalog,user);
      check(previous.rev===old.rev,"Your copy changed. Reopen it before saving.",409);
      this.run("UPDATE item SET published=?,rev=? WHERE id=?",next.published,next.rev,id);
      const action=!old.published && input.publish ? "publish" : "change";
      // First public diff starts at the source, not a private intermediate draft.
      if (action==="publish") {
        const first=obj(this.one("SELECT * FROM revision WHERE asset=? AND rev=1",id));
        this.revision(next,user,action,changes(first,next));
      } else this.revision(next,user,action,delta);
      if (override) moderate(delta);
      return card(next);
    });
  }
}
export const cardWithSettings = row => ({...card(row),settings:row.settings});
