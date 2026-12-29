/* This file is included only with a reviewed publication manifest. */
"use strict";
function createLibrary({$,el,clock,stamp,syncIndex,getItem,onFeedback,snapshot,resume}) {
  const service = location.origin === "https://library.virtualmatter.ai";
  const identity = $("#identity"), panel = $("#account-content"), status = $("#account-status");
  const accountButton = $("#account"), error = $("#social-error");
  const reviews = $("#community"), fork = $("#fork"), branch = $("#branches");
  const git = $("#git"), download = $("#recipe"), pub = $("#publication");
  const labels = {note:"Comment",worked:"Worked for me",problem:"Found a problem"};
  let index = {}, selected = null, version = 0, attempt = 0, timer, staging;
  const nonce = () => crypto.randomUUID();
  const date = at => clock(at,stamp(at)+" UTC");
  const path = id => "items/"+id;
  const href = (caption,target,css) => {
    const link=el("a",caption,css);
    link.href=target;
    return link;
  };
  const makerLink = handle => href("@"+handle,"/?maker="+encodeURIComponent(handle),"maker-link");
  function itemLink(id,label) {
    const link=href(label||"#"+id,"/props/"+id,"item-link");
    if (getItem(id)) link.dataset.job=id;
    return link;
  }
  function note(message,where=error) {
    where.hidden=!message;
    where.textContent=message;
  }
  function button(label,fn,css="small-action",where=error) {
    const b=el("button",label,css);
    b.type="button";
    b.onclick=async()=>{
      b.disabled=true;
      note("",where);
      try {await fn(b);} catch (err) {note(err.message,where);}
      finally {b.disabled=false;}
    };
    return b;
  }
  const action = (label,fn,css="small-action") => button(label,fn,css,status);
  async function api(endpoint,body) {
    const req={cache:"no-store",credentials:"same-origin",redirect:"error",signal:AbortSignal.timeout(30000)};
    if (body) Object.assign(req,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const res=await fetch("/community/"+endpoint,req);
    let value;
    try {value=await res.json();} catch {throw new Error("Community features are temporarily unavailable.");}
    if (!res.ok) {
      if (res.status===401 && !endpoint.endsWith("poll")) setAccount(null);
      throw new Error(value.error||"Please try again.");
    }
    return value;
  }
  const admin=createAdministration({$,el,api,nonce,stamp,snapshot,resume,expire:()=>setAccount(null)});
  function setAccount(account) {
    index.account=account;
    admin.account(account);
    accountButton.textContent=account ? "@"+account.handle : "Sign in";
    accountButton.hidden=false;
  }
  async function refresh(id) {
    const info=await api("index");
    index=info;
    setAccount(info.account);
    syncIndex(info,id);
    admin.resumed();
  }
  function profile() {
    const account=index.account;
    if (!account) return signIn();
    const profileLink=href("@"+account.handle,"https://make.virtualmatter.ai/u/"+account.handle,"maker-link");
    profileLink.target="_blank";
    profileLink.rel="noopener noreferrer";
    const title=el("p","Signed in as ");
    title.append(profileLink);
    panel.replaceChildren(title);
    if (index.installs) {
      const library=el("section");
      library.append(el("h3","Packages"),
        href("Export a package","https://make.virtualmatter.ai/library?mode=export","edition-link"),
        href(account.admin?"Submissions and review":"My submissions","https://make.virtualmatter.ai/library?mode=manage","edition-link"));
      panel.append(library);
    }
    if (index.originals?.length) {
      const owned=el("section");
      owned.append(el("h3","My originals"));
      const link=href("Browse my "+index.originals.length+" published "+(index.originals.length===1?"asset":"assets"),
        "/?maker="+encodeURIComponent(account.handle),"edition-link");
      owned.append(link);
      panel.append(owned);
    }
    if (index.remixes) {
      const owned=el("section");
      owned.append(el("h3","My remixes"));
      for (const item of index.mine) {
        const a=href(item.name,"/props/"+item.id,"edition-link");
        a.append(el("small",item.publishedAt ? "Published · v"+item.rev : "Private draft · v"+item.rev));
        owned.append(a);
      }
      if (!index.mine.length) owned.append(el("p","Copies you make will appear here."));
      if (index.credits) owned.append(action("Check outstanding payments",async()=>{
        await api("receipts",{});
        await refresh();
        profile();
        note("Receipts checked.",status);
      }));
      panel.append(owned);
    }
    const agents=el("details");
    const authorized=!!account.agentUntil;
    agents.append(el("summary","Agent comments"+(authorized ? " · active" : "")),
      el("p","An agent key lasts 24 hours. An agent can post public comments under your handle with an Agent label. It cannot rate, pay, publish or edit."));
    const output=el("div",null,"key-output");
    const revoke=action("Revoke key",async()=>{
      await api("agents",{create:false});
      await refresh();
      profile();
      note("Agent access revoked.",status);
    });
    revoke.hidden=!authorized;
    const issue=action(authorized?"Replace key":"Create comment key",async()=>{
      if (authorized && !confirm("Revoke the current comment key and issue a new one?")) return;
      const result=await api("agents",{create:true});
      const field=el("input");
      field.readOnly=true;
      field.type="password";
      field.value=result.token;
      field.autocomplete="off";
      field.setAttribute("aria-label","Comment key");
      field.onfocus=()=>field.select();
      output.replaceChildren(el("p","Store this once as MATTERLIBRARY_AGENT_TOKEN. Keep it out of prompts and source files."),field,
        action("Copy key",async()=>{await navigator.clipboard.writeText(result.token);note("Key copied.",status);}),
        action("Show key",b=>{field.type=field.type==="text"?"password":"text";b.textContent=field.type==="text"?"Show key":"Hide key";}));
      issue.hidden=true;
      revoke.hidden=false;
      index.account.agentUntil=result.expires;
    });
    agents.append(issue,revoke,output);
    panel.append(agents,action("Sign out",async()=>{
      await api("logout",{});
      setAccount(null);
      identity.close();
      location.reload();
    }));
    if (!identity.open) identity.showModal();
  }
  function stop() {
    attempt++;
    clearTimeout(timer);
    if (staging) api("cancel",{}).catch(()=>{});
    staging=false;
    panel.replaceChildren();
    note("",status);
  }
  identity.onclose=stop;
  $("#identity .dismiss").onclick=()=>identity.close();
  async function signIn(challenge,charge) {
    note("",status);
    const token=++attempt;
    if (!identity.open) identity.showModal();
    panel.replaceChildren(el("p","Starting Virtual Matter sign-in…"));
    try {
      const result=challenge||await api("login",{});
      if (token!==attempt || !identity.open) return;
      staging=true;
      const link=href(charge ? "Approve in Virtual Matter" : "Continue to Virtual Matter",result.url,"small-action primary");
      link.target="_blank";
      link.rel="noopener noreferrer";
      panel.replaceChildren(el("p",charge || "Sign in with your Virtual Matter maker account. Check that the code matches, approve, then return here."),
        el("code",result.code,"login-code"),link);
      note("Waiting for approval…",status);
      const wait=seconds=>{
        timer=setTimeout(async()=>{
          if(token!==attempt || !identity.open) return;
          try {
            const response=await api("poll",{});
            if(token!==attempt || !identity.open) return;
            if(response.wait) return wait(response.wait);
            staging=false;
            const hadFeedback=reviews.open, hadFork=fork.open;
            await refresh(response.copy?.id);
            if(!response.copy && selected) {
              await show(selected.id,version);
              reviews.open=hadFeedback;
              fork.open=hadFork;
            }
            identity.close();
          } catch(err) {if(token===attempt) note(err.message,status);}
        },seconds*1000+120);
      };
      wait(result.wait);
    } catch(err) {
      if (token!==attempt) return;
      panel.replaceChildren(action("Try again",()=>signIn()));
      note(err.message,status);
    }
  }
  accountButton.onclick=()=>profile();

  function feedback(info,epoch) {
    const {item,account}=info;
    const id=item.id, container=$(".feedback");
    const stats=info.feedback;
    const score=$('#community summary strong');
    score.textContent=(stats.count ? "★ "+(stats.total/stats.count).toFixed(1)+" ("+stats.count+")" : "")+
      (stats.count && stats.comments ? " · " : "")+(stats.comments ? stats.comments+(stats.comments===1?" comment":" comments") : "");
    const previous=$(".feedback textarea")?.value||"";
    const previousKind=$(".feedback select")?.value;
    container.replaceChildren();
    function update(res,success) {
      if (epoch!==version) return;
      info.feedback=res.feedback;
      const {count,total,comments}=res.feedback;
      onFeedback(id,{count,total,comments});
      feedback(info,epoch);
      note(success,$(".feedback .response"));
    }
    const response=el("p","","response");
    response.setAttribute("role","status");
    response.hidden=true;
    if (account) {
      const rate=async rating=>update(await api(path(id)+"/rate",{rating}),
        rating===null?"Rating cleared.":"You rated this "+rating+" out of 5.");
      const row=el("div",null,"stars");
      row.setAttribute("role","group");
      row.setAttribute("aria-label","Your rating");
      for (let n=0;n<=5;n++) {
        const star=button(n?"★":"0",()=>rate(n),n?"star":"zero",response);
        star.setAttribute("aria-label",n+(n===1?" star":" stars"));
        star.title=n+" out of 5";
        star.setAttribute("aria-pressed",String(stats.yours===n));
        if (stats.yours===0 ? n===0 : n && stats.yours>=n) star.classList.add("filled");
        row.append(star);
      }
      if (stats.yours!==null) row.append(button("Clear",()=>rate(null),"clear-vote",response));
      const who=el("p",stats.yours===null ? "Rate this asset" : "Your rating · "+stats.yours+" / 5","mini");
      const text=el("textarea");
      text.maxLength=1500;
      text.rows=3;
      text.placeholder="What worked? What could improve?";
      text.setAttribute("aria-label","Public comment");
      text.value=previous;
      const kind=el("select");
      kind.setAttribute("aria-label","Feedback type");
      for (const [k,v] of Object.entries(labels)) kind.append(new Option(v,k));
      if (previousKind) kind.value=previousKind;
      const buttons=el("div",null,"comment-tools");
      let key=nonce();
      const reset=()=>{key=nonce();};
      kind.onchange=reset;
      text.oninput=reset;
      const submit=button("Post publicly",async()=>{
        if(!text.value.trim()) throw new Error("Write a comment first.");
        const payload={text:text.value,kind:kind.value,nonce:key};
        const res=await api(path(id)+"/comment",payload);
        if (payload.nonce===key) text.value="";
        update(res,"Comment posted.");
      },"small-action primary",response);
      buttons.append(kind,submit);
      container.append(who,row,el("p","Public comment as @"+account.handle,"mini"),text,buttons);
    } else {
      container.append(button("Sign in to rate or comment",()=>signIn()));
      if (!stats.count) container.append(el("p","No ratings yet.","mini"));
    }
    const messages=el("div",null,"posts");
    const more=button("Earlier comments",async()=>{
      const next=await api(path(id)+"?before="+more.dataset.cursor);
      if (epoch===version) fill(next.feedback);
    },"small-action",response);
    function fill(data) {
      for (const m of data.messages) {
        const post=el("article"), line=el("div",null,"post-meta");
        line.append(makerLink(m.handle));
        if (m.agent) line.append(el("span","Agent","agent-tag"));
        if (m.kind!=="note") line.append(el("span",labels[m.kind],m.kind));
        line.append(date(m.at));
        post.append(line,el("p",m.body));
        if (m.own || account?.role==="admin") post.append(button("Remove",async()=>{
          if (!confirm("Remove this public comment?")) return;
          update(await api(path(id)+"/remove",{comment:m.id}),"Comment removed.");
        },"remove",response));
        messages.append(post);
      }
      more.dataset.cursor=data.next||"";
      more.hidden=!data.next;
    }
    fill(stats);
    if(!stats.comments) messages.append(el("p","No comments yet.","mini"));
    container.append(response,messages,more);
  }

  const noun=number => number+(number===1 ? " credit" : " credits");
  const terms = item => ({
    free:"Free",closed:"Off",tip:"Optional tip",required:"From "+noun(item.price)
  })[item.mode];
  function copyEditor(info,epoch) {
    const {item,account,mine,allowed,settings}=info;
    const block=$(".editor");
    const heading=$("#fork summary span");
    const current=item.id;
    const owned=mine && !!item.publishedAt;
    const prefix=path(current);
    const response=el("p","","response");
    response.hidden=true;
    response.setAttribute("role","status");
    const control=(label,field,where=block)=>{
      const box=el("label");
      box.append(el("span",label),field);
      where.append(box);
      return field;
    };
    const number=(start,min=0,max=1000000,step="1")=>{
      const field=el("input");
      Object.assign(field,{type:"number",min,max,step,value:start});
      return field;
    };
    block.replaceChildren();
    fork.hidden=!info.remixes;
    heading.textContent=mine ? owned ? "Edit recipe" : "Edit draft" : "Remix";
    $("#fork summary strong").textContent=terms(item);
    if (!info.remixes) return;
    if (!mine && item.mode==="closed") {
      block.append(el("p","The maker has turned off remixing for this asset."));
      return;
    }
    if (!account) {
      block.append(button("Sign in to remix",()=>signIn()));
      return;
    }
    function forkControl(where) {
      const required=!mine && item.mode==="required";
      const tip=!mine && item.mode==="tip";
      if (required && !info.credits) {
        where.append(el("p","Credit purchases are currently unavailable."));
        return;
      }
      const amount=number(required?item.price:0,required?item.price:0);
      if ((required||tip) && info.credits) {
        control(required ? "Credits · minimum "+item.price : "Optional tip · suggested "+item.price,amount,where);
      }
      where.append(el("p","Your fork will be publicly credited to @"+account.handle+". Your edits stay private until you publish."));
      let key=nonce();
      const make=button("Make a copy",async()=>{
        const value=amount.valueAsNumber;
        if(!amount.checkValidity()||!Number.isInteger(value)) throw new Error("Enter a whole number of credits.");
        const result=await api(prefix+"/fork",{rev:item.rev,amount:value,confirm:true,nonce:key});
        if(epoch!==version) return;
        if (result.copy) await refresh(result.copy.id);
        else await signIn(result,"Approve "+noun(value)+" to @"+item.maker+" for "+item.name+
          " v"+item.rev+". Match this code, approve and return here.");
      },"small-action primary",response);
      const update=()=>{
        key=nonce();
        make.textContent=amount.valueAsNumber>0 ? "Pay "+noun(amount.valueAsNumber)+" & remix" : "Make a free copy";
      };
      amount.oninput=update;
      update();
      where.append(make);
    }
    if (!mine) {
      forkControl(block);
      block.append(response);
      return;
    }
    const name=control("Title",el("input"));
    name.value=item.name;
    name.maxLength=54;
    const description=control("Description",el("textarea"));
    description.maxLength=320;
    description.rows=3;
    description.value=item.description;
    const fields={}, grid=el("div",null,"adjust");
    for (const [key,rule] of Object.entries(allowed)) {
      let input, read;
      const val=settings[key];
      const label=key.replace(/_/g," ").replace(/([a-z])([A-Z])/g,"$1 $2");
      if(rule.choices) {
        input=el("select");
        rule.choices.forEach((v,i)=>input.append(new Option(v,i)));
        input.value=rule.choices.indexOf(val);
        read=()=>rule.choices[input.selectedIndex];
      } else if (rule.type==="hex6") {
        input=el("input");
        input.type="color";
        input.value="#"+val;
        read=()=>input.value.slice(1);
      } else {
        input=number(val,rule.min,rule.max,rule.type==="integer"?"1":"any");
        read=()=>input.valueAsNumber;
      }
      fields[key]=read;
      control(label,input,grid);
    }
    block.append(grid);
    const mode=control("Remix permissions",el("select"));
    const options={closed:"Off",free:"Free",tip:"Optional tip",required:"Minimum credits"};
    for (const [k,v] of Object.entries(options)) {
      const option=new Option(v,k);
      const pay=["tip","required"].includes(k);
      option.disabled=(pay&&!info.credits) || (item.floor && ["free","tip"].includes(k));
      mode.append(option);
    }
    mode.value=item.mode;
    const fee=control("Credits",number(item.price||item.floor||1,item.floor||1));
    mode.onchange=()=>{
      fee.parentElement.hidden=!["tip","required"].includes(mode.value);
      fee.parentElement.firstChild.textContent=mode.value==="tip"?"Suggested credits":"Minimum credits";
    };
    mode.onchange();
    if(item.floor) block.append(el("p","This remix inherits a minimum of "+noun(item.floor)+".","mini"));
    if (!info.credits) block.append(el("p","Tips and credit purchases are currently unavailable.","mini"));
    const save=async publish=>{
      if(!name.value.trim()||!description.value.trim()) throw new Error("Add a title and description.");
      for (const field of block.querySelectorAll("input")) {
        if (!field.closest("[hidden]") && !field.reportValidity()) return;
      }
      const params={rev:item.rev,name:name.value,description:description.value,mode:mode.value,
        price:fee.parentElement.hidden?0:fee.valueAsNumber,publish,
        settings:Object.fromEntries(Object.entries(fields).map(([k,read])=>[k,read()]))};
      if (publish) {
        const release=["free","tip"].includes(mode.value) ?
          "Anyone will be able to download and keep the source and Git history." :
          "Your listing and attribution will be public. Previous downloads cannot be recalled.";
        if (!confirm("Publish “"+name.value+"” as @"+account.handle+"? "+release)) return;
      }
      const result=await api(prefix+"/save",params);
      if (epoch!==version) return;
      await refresh(result.copy.id);
      if (!publish) fork.open=true;
      note(publish?"Revision published.":"Draft saved.",$("#message"));
    };
    if (!owned) block.append(button("Save draft",()=>save(false),"small-action",response));
    block.append(button(owned?"Publish changes":"Publish remix",()=>save(true),"small-action primary",response));
    if(owned) {
      const copy=el("details");
      copy.append(el("summary","Make another copy"));
      forkControl(copy);
      block.append(copy);
    }
    block.append(response);
  }

  function provenance(info) {
    const {item,tree}=info;
    branch.replaceChildren();
    branch.hidden=!tree.length;
    if(item.parent) {
      const by=$("#byline");
      by.replaceChildren("By ",makerLink(item.maker)," · Remixed from ",
        itemLink(item.parent,item.parentName)," by ",makerLink(item.parentMaker));
    }
    if (!tree.length) return;
    const count=new Set(tree.map(rev=>rev.id)).size;
    $("#timeline > summary").textContent="History · "+count+(count===1?" remix":" remixes");
    branch.append(el("h3","Remix history"));
    for (const rev of [...tree].reverse()) {
      const entry=el("div",null,"history-row");
      const verb={fork:"Remixed",change:rev.published?"Updated":"Saved privately",publish:"Published"}[rev.action];
      const title=el("div",verb+" ");
      const name=(rev.name||"#"+rev.id)+" v"+rev.rev;
      title.append(rev.available ? itemLink(rev.id,name) : name," by ",makerLink(rev.actor));
      if(rev.action==="fork") {
        const parent=tree.find(r=>r.id===rev.parent && r.rev===rev.parentRev);
        title.append(" from ",itemLink(rev.parent,(parent?.name||$("#publication").dataset.title||"#"+rev.parent)+(rev.parentRev?" v"+rev.parentRev:"")));
      }
      entry.append(title,date(rev.at));
      if (rev.delta.length) {
        const diff=el("details",null,"diff");
        diff.append(el("summary",rev.delta.length===1?"1 change":rev.delta.length+" changes"));
        for(const change of rev.delta) {
          const key=change.key.replace(/^settings\./,"").replace(/_/g," ");
          diff.append(el("p",key+(change.hidden?" · protected": " · "+change.before+" → "+change.after)));
        }
        entry.append(diff);
      }
      branch.append(entry);
    }
  }
  function offerClone(id) {
    const command="git clone --origin library https://library.virtualmatter.ai/git/"+id+".git";
    const clone=$("#clone");
    $(".access").hidden=false;
    clone.hidden=false;
    clone.title=command;
    clone.onclick=async()=>{
      try {
        await navigator.clipboard.writeText(command);
        $("#message").textContent="Git command copied";
      } catch { $("#message").textContent=command; }
    };
  }
  async function show(id,epoch) {
    try {
      const info=await api(path(id));
      if(version!==epoch) return;
      if (info.item.id!==id) throw new Error("Unrecognized asset.");
      setAccount(info.account);
      provenance(info);
      admin.detail(selected?.sourceKit?null:info.item);
      if (info.item.parent) {
        git.hidden=download.hidden=!info.downloadable;
        if (info.downloadable) {
          download.href="/community/"+path(id)+"/source";
          download.download="matterlibrary-"+id+"-v"+info.item.rev+".zip";
          git.href="/community/"+path(id)+"/git";
          git.download="matterlibrary-"+id+"-v"+info.item.rev+".bundle";
          if (info.remixes && info.item.publishedAt && ["free","tip"].includes(info.item.mode)) offerClone(id);
        }
      }
      reviews.hidden=!info.item.publishedAt;
      if (!reviews.hidden) feedback(info,epoch);
      copyEditor(info,epoch);
      if (info.mine && !info.item.publishedAt) fork.open=true;
    } catch (err) {
      if (version===epoch) note(err.message);
    }
  }
  function hide() {
    version++;
    selected=null;
    admin.detail(null);
    $(".feedback").replaceChildren();
    $(".editor").replaceChildren();
    branch.replaceChildren();
    git.hidden=reviews.hidden=fork.hidden=branch.hidden=true;
    git.removeAttribute("href");
    git.removeAttribute("download");
    $("#clone").hidden=true;
    $("#clone").onclick=null;
    $("#clone").removeAttribute("title");
    reviews.open=fork.open=false;
    note("");
  }
  function open(e,release) {
    hide();
    const by=$("#byline");
    by.hidden=pub.hidden=!release;
    if (!release) return;
    by.replaceChildren("By ",makerLink(e.copy?.maker||release.maker));
    if (!e.copy && release.id!==e.id) by.append(" · ",itemLink(release.id,"Latest edition"));
    pub.replaceChildren();
    pub.dataset.title=release.title||"#"+release.id;
    const source=el("div",null,"history-row");
    source.append("Source released · ",makerLink(release.publisher),date(release.sourceAt));
    const first=el("div",null,"history-row");
    first.append("First published by ",makerLink(release.publisher),date(release.publishedAt));
    const author=el("div",null,"history-row");
    author.append("Original by ",makerLink(release.maker)," · ",
      href("Maker profile","https://make.virtualmatter.ai/u/"+release.maker,"maker-link"),
      " · ",href("History JSON","/api/v1/history/"+release.id+".json","item-link"));
    pub.append(source,first,author);
    for (const upstream of release.upstream||[]) {
      const node=el("div",null,"history-row");
      node.append("Uses ",itemLink(upstream.listing,upstream.package)," by ",makerLink(upstream.maker)," · ",upstream.release.slice(0,8));
      pub.append(node);
    }
    for(const entry of release.edits||[]) {
      const row=el("div",null,"history-row");
      row.append("Edited by ",makerLink(entry.actor)," · "+entry.fields.join(", ")+" ",date(entry.at));
      pub.prepend(row);
    }
    if (!e.copy && release.id!==e.id) return;
    if(!e.copy) {
      git.hidden=false;
      git.href="/api/v1/git/"+release.id+".bundle";
      git.download="matterlibrary-"+release.id+".bundle";
      offerClone(release.id);
    }
    selected=e;
    if (service) show(e.id,version);
  }
  async function start() {
    if (!service) return;
    try {await refresh();}
    catch {
      accountButton.hidden=false;
      accountButton.textContent="Retry sign-in service";
      accountButton.onclick=async()=>{await start(); if(index.items) accountButton.onclick=()=>profile();};
    }
  }
  const statusLabel = row => (row.publishedAt ? "Remix · v" : "Private draft · v") + row.rev;
  return {start,open,hide,makerLink,statusLabel,admin};
}
