"use strict";
// Visible only to a verified administrator. The server independently checks
// the account and exact, reviewed release IDs on every operation.
function createAdministration({$,el,api,nonce,stamp,snapshot,resume,expire}) {
  const picked=new Set(), results=$("#results");
  let handle="", detail=null, selecting=false, matching=[], anchor=null, grid=true;
  let epoch=0, busy=false, expiry, restored=false;
  const flashKey="matterlibrary.admin.result";
  const noun=n=>n+(n===1?" asset":" assets");
  const button=(label,fn,style="")=>{
    const b=el("button",label,"manage-button "+style);
    b.type="button";
    b.addEventListener("click",fn);
    return b;
  };
  const entry=el("div",null,"manage-entry");
  entry.hidden=true;
  const start=button("Select",()=>mode(!selecting),"select-start");
  start.title="Select multiple assets";
  const trash=button("Trash",()=>showTrash());
  entry.append(start,trash);
  $(".collection-line").append(entry);
  const inline=el("div",null,"manage-inline");
  inline.hidden=true;
  inline.append(button("Edit asset",()=>edit(detail.id)),button("Delete…",()=>review("delete",[detail.id]),"danger"));
  $("#byline").after(inline);

  const bar=el("section",null,"manage-bar");
  bar.hidden=true;
  bar.setAttribute("aria-label","Manage selection");
  const tally=el("strong");
  tally.setAttribute("role","status");
  const selectAll=button("Select all matching",()=>{
    for (const id of matching) picked.add(id);
    anchor=null;
    paint();
  });
  const clear=button("Clear",()=>{picked.clear();anchor=null;paint();},"muted");
  const tag=button("Tags…",()=>tagDialog([...picked]));
  const remove=button("Delete…",()=>review("delete",[...picked]),"danger");
  const done=button("Done",()=>{mode(false);start.focus({preventScroll:true});});
  const actions=el("div",null,"manage-actions");
  actions.append(tag,remove,done);
  const basics=el("div",null,"manage-basics");
  basics.append(tally,selectAll,clear);
  bar.append(basics,actions);
  $(".result-bar").after(bar);
  const cards=()=>results.querySelectorAll(".card[data-job]");
  function paint() {
    bar.hidden=!selecting;
    start.setAttribute("aria-pressed",String(selecting));
    const selected=matching.reduce((n,id)=>n+Number(picked.has(id)),0);
    const outside=picked.size-selected;
    tally.textContent=picked.size+" selected"+(outside?" · "+outside+" outside filter":"");
    selectAll.textContent="Select all matching ("+matching.length+")";
    selectAll.disabled=selected===matching.length;
    clear.disabled=tag.disabled=remove.disabled=!picked.size;
    remove.textContent=picked.size?"Delete "+picked.size+"…":"Delete…";
    for (const card of cards()) {
      const id=Number(card.dataset.job);
      if (selecting && matching.includes(id)) {
        if (!card.hasAttribute("aria-checked")) {
          card.dataset.link=card.getAttribute("href");
          card.removeAttribute("href");
          card.setAttribute("role","checkbox");
          card.tabIndex=0;
          const box=el("span","✓","selection-check");
          box.setAttribute("aria-hidden","true");
          card.querySelector(".shot").append(box);
        }
        card.setAttribute("aria-checked",String(picked.has(id)));
      } else if (card.hasAttribute("aria-checked")) {
        card.setAttribute("href",card.dataset.link);
        delete card.dataset.link;
        for (const key of ["role","tabindex","aria-checked"]) card.removeAttribute(key);
        card.querySelector(".selection-check")?.remove();
      }
    }
  }
  function mode(on) {
    selecting=!!(on && handle && grid);
    picked.clear();
    anchor=null;
    paint();
    if (selecting) selectAll.focus({preventScroll:true});
  }
  function choose(event) {
    const card=event.target.closest(".card[aria-checked]");
    if (!selecting || !card) return;
    if (event.type==="keydown" && ![" ","Enter"].includes(event.key)) return;
    event.preventDefault();
    event.stopPropagation();
    if (event.repeat) return;
    const id=Number(card.dataset.job);
    const last=matching.indexOf(anchor), now=matching.indexOf(id);
    if (now===-1) return;
    const ids=event.shiftKey && last!==-1 ? matching.slice(Math.min(now,last),Math.max(now,last)+1) : [id];
    const uncheck=picked.has(id);
    for (const value of ids) {
      if (uncheck) picked.delete(value);
      else picked.add(value);
    }
    anchor=id;
    paint();
  }
  results.addEventListener("click",choose);
  results.addEventListener("keydown",choose);
  document.addEventListener("keydown",event=>{
    if (selecting && event.key==="Escape" && !$("dialog[open]")) {
      event.preventDefault();
      mode(false);
      start.focus({preventScroll:true});
    }
  });

  // One dialog works both over an asset and over the collection. All text,
  // including archived titles and Lua, is inserted as plain text.
  const dialog=el("dialog");
  dialog.id="manage-dialog";
  dialog.setAttribute("aria-labelledby","manage-title");
  const title=el("h2");
  title.id="manage-title";
  const top=el("div",null,"topline");
  const cancel=button("Cancel",()=>dialog.close(),"muted");
  const body=el("div",null,"manage-body"), foot=el("div",null,"manage-foot");
  const error=el("p",null,"manage-error");
  error.setAttribute("role","alert");
  top.append(title,cancel);
  dialog.append(top,body,foot);
  document.body.append(dialog);
  dialog.addEventListener("cancel",e=>{if (busy) e.preventDefault();});
  dialog.addEventListener("close",()=>{
    if (dialog.open) return;
    epoch++;
    body.replaceChildren();
    foot.replaceChildren();
  });
  function screen(caption,wide=false) {
    const token=++epoch;
    title.textContent=caption;
    dialog.classList.toggle("edit",wide);
    body.replaceChildren();
    foot.replaceChildren(error);
    error.textContent="";
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop=0;
    cancel.focus({preventScroll:true});
    return ()=>token===epoch && dialog.open && !!handle;
  }
  async function run(valid,task) {
    if (!valid() || busy) return;
    error.textContent="";
    busy=true;
    dialog.setAttribute("aria-busy","true");
    const enabled=[...dialog.querySelectorAll("input:enabled,textarea:enabled,select:enabled,button:enabled")];
    enabled.forEach(b=>b.disabled=true);
    try {await task();}
    catch (err) {
      if (valid()) error.textContent=err.message;
    } finally {
      busy=false;
      dialog.removeAttribute("aria-busy");
      enabled.forEach(b=>b.disabled=false);
    }
  }
  function finish(response) {
    try {
      sessionStorage.setItem(flashKey,JSON.stringify({...response,handle,view:snapshot(),time:Date.now()}));
    } catch { /* The edit is durable even with browser storage disabled. */ }
    if (response.action==="delete" && $("#detail").open) location.replace("/");
    else location.reload();
  }
  const toast=el("div",null,"manage-toast");
  toast.setAttribute("role","status");
  toast.hidden=true;
  document.body.append(toast);
  function resumed() {
    if (restored || !handle) return;
    restored=true;
    let data;
    try {
      data=JSON.parse(sessionStorage.getItem(flashKey)||"null");
      sessionStorage.removeItem(flashKey);
    } catch {return;}
    if (!data || data.handle!==handle || Date.now()-data.time>120000) return;
    resume(data.view);
    const text={restore:"restored",delete:"moved to Trash",tag:"tagged",untag:"updated",edit:"updated"};
    toast.replaceChildren(el("span",noun(data.count)+" "+text[data.action]));
    if (data.action==="delete") toast.append(button("Undo",()=>showTrash(data.seq)));
    toast.append(button("Dismiss",()=>toast.hidden=true,"muted"));
    toast.hidden=false;
    setTimeout(()=>toast.hidden=true,18000);
  }
  function rowLabel(item) {
    const node=el("span",null,"manage-name");
    node.append(el("strong",item.name),el("small","#"+item.id+" · @"+item.maker));
    return node;
  }
  function list(items,images=true) {
    const ul=el("ul",null,"manage-list");
    ul.tabIndex=0;
    for (const item of items) {
      const li=el("li");
      if (images && item.preview) {
        const image=el("img");
        image.alt="";
        image.loading="lazy";
        image.src=item.preview;
        li.append(image);
      }
      li.append(rowLabel(item));
      ul.append(li);
    }
    return ul;
  }
  async function review(action,ids,extra={}) {
    const valid=screen("Checking selection…");
    const request={action,ids,...extra};
    try {
      const plan=await api("admin/preview",request);
      if (!valid()) return;
      const n=plan.items.length, deleting=action==="delete", restoring=action==="restore";
      const verb={delete:"Delete",restore:"Restore",tag:"Add tag to",untag:"Remove tag from"}[action];
      title.textContent=verb+" "+noun(n)+"?";
      const explanation=deleting
        ? "This removes "+(n===1?"the listing":"the listings")+", downloads and Git access from the public Library. An admin can restore "+(n===1?"it":"them")+" from Trash."
        : restoring ? "Restore "+(n===1?"this listing":"these listings")+" with history, feedback and files."
        : (action==="tag"?"Add “":"Remove “")+request.tag+"”. Only listings that change are shown.";
      body.append(el("p",explanation,"manage-hint"));
      const visible=new Set(matching);
      const outside=plan.items.filter(i=>!visible.has(i.id)).length;
      if (outside && !restoring && selecting)
        body.append(el("p",noun(outside)+" outside the current filter included.","manage-warning"));
      if (plan.blocked.length)
        body.append(el("p",noun(plan.blocked.length)+" will stay hidden until the parent is restored.","manage-warning"));
      body.append(list(plan.items,!restoring));
      if (plan.affected.length) {
        body.append(el("p",noun(plan.affected.length)+" derived from this selection will also "+
          (deleting?"be hidden while the parent is in Trash.":"become visible."),"manage-warning"),
          list(plan.affected,false));
      }
      const payload={...request,expected:plan.expected,confirm:true,nonce:nonce()};
      const submit=button(deleting?"Delete "+noun(n):restoring?"Restore "+noun(n):"Apply to "+noun(n),()=>
        run(valid,async()=>finish(await api("admin/batch",payload))),deleting?"destructive":"apply");
      if (restoring) foot.append(button("Back to Trash",()=>showTrash(),"muted"));
      if (extra.tag) foot.append(button("Back",()=>tagDialog(ids,extra.tag,action),"muted"));
      foot.append(submit);
    } catch (err) {
      if (valid()) {title.textContent="Check selection";error.textContent=err.message;}
    }
  }
  function tagDialog(ids,value="",action="tag") {
    screen("Edit tags · "+noun(ids.length));
    const input=el("input");
    input.maxLength=96;
    input.placeholder="Tag name";
    input.value=value;
    input.setAttribute("aria-label","Tag name");
    const select=el("select");
    select.setAttribute("aria-label","Tag action");
    select.append(new Option("Add tag","tag"),new Option("Remove tag","untag"));
    select.value=action;
    const line=el("div",null,"tag-line");
    line.append(select,input);
    body.append(el("p","Keep all other tags. You can review the affected assets before saving.","manage-hint"),line);
    const next=button("Review changes",()=>review(select.value,ids,{tag:input.value.trim()}),"apply");
    input.oninput=()=>next.disabled=!input.value.trim();
    input.oninput();
    input.addEventListener("keydown",event=>{if (event.key==="Enter" && !next.disabled) next.click();});
    foot.append(next);
    input.focus();
  }
  async function showTrash(batch) {
    const valid=screen("Trash");
    try {
      const data=await api("admin");
      if (!valid()) return;
      const rows=data.trash;
      if (batch) {
        const ids=rows.filter(r=>r.batch===batch).map(r=>r.id);
        if (ids.length) return review("restore",ids);
      }
      title.textContent="Trash · "+rows.length;
      const chosen=new Set();
      const query=el("input");
      query.type="search";
      query.placeholder="Search by title, maker or ID";
      query.setAttribute("aria-label","Search Trash");
      const tools=el("div",null,"trash-tools"), ul=el("ul",null,"manage-list trash-list");
      let hits=[];
      const all=button("Select all",()=>{for(const r of hits) chosen.add(r.id);draw();});
      const none=button("Clear",()=>{chosen.clear();draw();},"muted");
      const next=button("Restore…",()=>review("restore",[...chosen]),"apply");
      const status=el("span",null,"manage-hint");
      status.setAttribute("role","status");
      function update() {
        next.disabled=none.disabled=!chosen.size;
        status.textContent=chosen.size+" selected";
        all.disabled=hits.every(r=>chosen.has(r.id));
      }
      function draw() {
        const q=query.value.trim().toLowerCase();
        hits=rows.filter(r=>(r.name+" @"+r.maker+" #"+r.id+" @"+r.actor).toLowerCase().includes(q));
        all.textContent="Select all matching ("+hits.length+")";
        ul.replaceChildren();
        for (const r of hits) {
          const li=el("li"), label=el("label"), box=el("input");
          box.type="checkbox";
          box.checked=chosen.has(r.id);
          box.onchange=()=>{if(box.checked) chosen.add(r.id);else chosen.delete(r.id);update();};
          const info=rowLabel(r);
          info.append(el("small","Deleted by @"+r.actor+" · "+stamp(r.at)+" UTC"));
          label.append(box,info);
          li.append(label);
          ul.append(li);
        }
        if (!hits.length) ul.append(el("li","No matches"));
        update();
      }
      if (rows.length) {
        query.oninput=draw;
        tools.append(all,none);
        body.append(query,tools,ul);
        foot.append(status,next);
        draw();
      } else body.append(el("p","Trash is empty.","manage-hint"));
      if (data.recent.length) {
        const details=el("details",null,"manage-history");
        details.append(el("summary","Recent admin activity"));
        const what={edit:"Edited",delete:"Deleted",restore:"Restored",tag:"Tagged",untag:"Removed a tag from"};
        for (const a of data.recent) {
          const line=el("p",what[a.action]+" "+noun(a.count)+" · @"+a.actor);
          line.append(el("small",stamp(a.at)+" UTC"));
          details.append(line);
        }
        body.append(details);
      }
    } catch(err) {if (valid()) error.textContent=err.message;}
  }
  async function edit(id) {
    const valid=screen("Edit asset",true);
    const endpoint="admin/"+id;
    body.append(el("p","Loading #"+id+"…","manage-hint"));
    try {
      const item=await api(endpoint);
      if (!valid()) return;
      const values=item.values, remix=item.kind==="remix";
      const fields=new Map();
      title.textContent="Edit asset #"+id;
      body.replaceChildren(el("p","Published by @"+item.maker+" · Editing as @"+handle,"manage-hint"));
      const input=(key,label,value,max,rows=0,parent=body)=>{
        const field=el("label",null,"manage-field");
        const box=el(rows?"textarea":"input");
        box.name=key;
        if (rows) box.rows=rows;
        if (max) box.maxLength=max;
        box.value=value;
        field.append(el("span",label),box);
        parent.append(field);
        fields.set(key,{box,label,initial:box.value});
        return box;
      };
      input("name","Name",values.name,remix?54:120).required=true;
      input("description","Description",values.description,remix?320:1200,3).required=true;
      const tags=input("tags","Search tags · one per line",values.tags.join("\n"),12000,3);
      tags.spellcheck=false;
      let fileChange=()=>null, getSettings=null;
      if (remix) {
        const tuning=el("details");
        tuning.append(el("summary","Recipe settings"));
        const controls=new Map();
        for (const [k,v] of Object.entries(values.settings)) {
          const rule=item.allowed[k];
          const label=el("label",null,"manage-field");
          label.append(el("span",k));
          const box=el(rule.choices?"select":"input");
          if (rule.choices) for (const option of rule.choices) box.append(new Option(option,option));
          else if (rule.type==="hex6") box.pattern="[0-9a-fA-F]{6}";
          else {
            box.type="number";box.min=rule.min;box.max=rule.max;
            box.step=rule.type==="integer"?"1":"any";
          }
          box.value=v;
          box.required=true;
          controls.set(k,box);
          label.append(box);tuning.append(label);
        }
        getSettings=()=>Object.fromEntries([...controls].map(([key,b])=>[key,
          typeof values.settings[key]==="number"?Number(b.value):b.value]));
        body.append(tuning);
      } else {
        const pair=el("div",null,"manage-pair");
        input("model","Model",values.model,100,0,pair);
        const density=input("defaultVpm","Suggested voxels/m",values.defaultVpm,0,0,pair);
        density.type="number";density.min=1;density.max=100000;density.step=1;density.required=true;
        body.append(pair);
        input("brief","Brief",values.brief,8000,4);
        if (item.covers.length>1) {
          const visual=el("div",null,"manage-cover"), image=el("img");
          const label=el("label",null,"manage-field"), box=el("select");
          image.alt="Selected gallery preview";
          for (const c of item.covers) box.append(new Option(c.label,c.id));
          box.value=values.cover;
          box.onchange=()=>image.src=item.covers.find(c=>c.id===box.value).url;
          box.onchange();
          fields.set("cover",{box,label:"Gallery image",initial:box.value});
          label.append(el("span","Gallery image"),box);
          visual.append(image,label);
          body.append(visual);
        }
        fileChange=sourceEditor(item,endpoint,valid);
      }
      const summary=el("p",null,"manage-hint");
      summary.textContent="Changes are public and attributed to your account. Original maker and publisher credits stay in place.";
      body.append(summary);
      const save=button("Save changes",()=>{
        error.textContent="";
        const invalid=[...body.querySelectorAll("input,textarea,select")].find(b=>!b.checkValidity());
        if (invalid) {
          const section=invalid.closest("details");if (section) section.open=true;
          invalid.reportValidity();return;
        }
        const patch={};
        for (const [key,{box,initial}] of fields) {
          if (box.value===initial) continue;
          patch[key]=key==="tags"?box.value.split("\n").map(t=>t.trim()).filter(Boolean):
            key==="defaultVpm"?Number(box.value):box.value.trim();
        }
        if (getSettings) {
          const settings=getSettings();
          if (JSON.stringify(settings)!==JSON.stringify(values.settings)) patch.settings=settings;
        }
        const file=fileChange();
        if (file===false) return;
        if (!Object.keys(patch).length && !file) {error.textContent="No changes to save.";return;}
        const payload={action:"edit",expected:item.expected,confirm:true,patch,nonce:nonce()};
        if (file) payload.file=file;
        run(valid,async()=>finish(await api(endpoint,payload)));
      },"apply");
      foot.append(save);
    } catch (err) {if (valid()) error.textContent=err.message;}
  }
  function sourceEditor(item,endpoint,valid) {
    const details=el("details",null,"manage-source");
    const hint=el("p","Edit one existing text file per revision. Downloads and Git will update. Preview images refer to the original build.","manage-hint");
    const select=el("select");
    select.setAttribute("aria-label","Recipe file");
    for (const path of item.files) select.append(new Option(path,path));
    const code=el("textarea");
    code.setAttribute("aria-label","File contents");
    code.spellcheck=false;code.autocapitalize="off";code.autocomplete="off";
    code.rows=13;code.wrap="off";code.disabled=true;
    const label=el("label",null,"source-approval"), check=el("input");
    check.type="checkbox";
    label.append(check,el("span","I reviewed this file and want to publish it to everyone."));
    label.hidden=true;
    const reset=button("Discard file changes",()=>{
      code.value=before;code.oninput();
    },"muted");
    reset.hidden=true;
    let before="", loaded="", token=0, waiting=false, endings="\n";
    async function read() {
      const stamp=++token;
      waiting=true;
      loaded="";code.value="";code.disabled=true;code.placeholder="Loading…";
      error.textContent="";
      const path=select.value;
      try {
        const file=await api(endpoint+"/file?path="+encodeURIComponent(path));
        if (!valid() || stamp!==token) return;
        if (item.expected!==file.expected) throw new Error("Asset changed. Reopen the editor.");
        loaded=path;
        endings=file.content.includes("\r\n")?"\r\n":"\n";
        code.value=file.content;before=code.value;code.disabled=false;
      } catch (err) {
        if (valid() && stamp===token) {
          error.textContent=err.message;
          code.placeholder="Could not load file. Close and reopen this section to try again.";
        }
      } finally {if (stamp===token) waiting=false;}
    }
    details.ontoggle=()=>{if (details.open && !loaded && !waiting) read();};
    select.onchange=read;
    code.oninput=()=>{
      select.disabled=code.value!==before;
      reset.hidden=label.hidden=!select.disabled;
      check.checked=false;
    };
    details.append(el("summary","Edit recipe files"),hint,select,code,label,reset);
    body.append(details);
    return ()=>{
      if (!loaded || before===code.value) return null;
      if (!check.checked) {
        details.open=true;
        error.textContent="Review and confirm the file change before publishing.";
        check.focus();
        return false;
      }
      return {path:loaded,content:code.value.replace(/\n/g,endings)};
    };
  }
  function present() {
    inline.hidden=!(handle && detail?.publishedAt);
    start.hidden=!grid;
    entry.hidden=!handle;
  }
  function account(value) {
    const next=value?.role==="admin"?value.handle:"";
    clearTimeout(expiry);
    if (handle!==next) {
      handle=next;
      mode(false);
      if (dialog.open) dialog.close();
      toast.hidden=true;
    }
    if (next) expiry=setTimeout(()=>{
      expire();
      toast.replaceChildren(el("span","Admin session expired. Sign in again to manage assets."),
        button("Dismiss",()=>toast.hidden=true,"muted"));
      toast.hidden=false;
    },Math.max(0,value.expires*1000-Date.now()));
    present();
  }
  return {
    account,resumed,
    detail(item) {detail=item;present();},
    results(page,items) {
      grid=page==="gallery";
      matching=grid ? items.filter(e=>!e.sourceKit&&(!e.copy||e.copy.publishedAt)).map(e=>e.id) : [];
      if (selecting && !grid) mode(false);
      if (selecting) paint();
      present();
    }
  };
}
