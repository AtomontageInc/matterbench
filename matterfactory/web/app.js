"use strict";
const $=id=>document.getElementById(id);
const esc=value=>String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const glyphs={
  bench:"M3 19V9l9-5 9 5v10M3 12h18M7 12v7m10-7v7M2 20h20",
  grid:"M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  flow:"M3 3h6v6H3zM15 15h6v6h-6zM9 6h6a3 3 0 0 1 3 3v6M3 15l6 6M3 21l6-6",
  tune:"M4 6h5m5 0h6M4 18h10m5 0h1M4 12h1m5 0h10M9 4v4M5 10v4m9 2v4",
  left:"m14.5 5-7 7 7 7",right:"m9 5 7 7-7 7",down:"m5 9 7 7 7-7",
  plus:"M12 5v14M5 12h14",x:"m5 5 14 14M19 5 5 19",
  play:"M6 4v16l14-8Z",stop:"M5 5h14v14H5Z",
  check:"M4 12.5 9.5 18 20 6",yes:"m7 12 3.5 3.5L17 9M12 2a10 10 0 1 0 0 20 10 10 0 1 0 0-20",
  warn:"M12 4 2 21h20L12 4ZM12 10v4m0 3v.2",
  draft:"M4 19 14 3l6 16H4Zm5-7 11 4M3 5h4M5 3v4",
  cube:"m12 2 9 5v10l-9 5-9-5V7ZM3 7l9 5 9-5m-9 5v10",
  dots:"M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
  rotate:"M5 3v5h5m-5 0a8.6 8.6 0 1 1-1 7M8 3",
  expand:"M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6",
  sound:"M3 9v6h4l5 4V5L7 9ZM16 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14",
  note:"M4 20h16M4 16l2-5L16 2l4 4-10 9zm10-11 4 4",
  save:"M12 2v13m-5-5 5 5 5-5M4 15v5h16v-5",
  pass:"m4 5 9 7-9 7m13-14v14",clock:"M12 7v5l3 2m-3-12a10 10 0 1 0 .01 0",
  film:"M3 5h18v14H3zM8 5v14M16 5v14M3 10h5m8 0h5M3 14h5m8 0h5",
  file:"M5 3h9l5 5v13H5zM14 3v5h5M9 13h6m-6 4h6",
  code:"M7 7l-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
  phone:"M7 2h10q2 0 2 2v16q0 2-2 2H7q-2 0-2-2V4q0-2 2-2Zm3 17h4",
  view:"M3 5h18v12H3zm9 12v4m-5 0h10",
  bookmark:"M6 4q0-1 1-1h10q1 0 1 1v17l-6-4-6 4z",
  arrow:"M3 12h17m-6-6 6 6-6 6",
  move:"M3 13a9 9 0 0 1 15-7l3 3m0-6v6h-6M21 13a9 9 0 0 1-15 5l-3-3m0 6v-6h6",
};
const icon=k=>`<svg class="ic" aria-hidden="true" viewBox="0 0 24 24" fill="${["play","stop"].includes(k)?"currentColor":"none"}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${glyphs[k]||glyphs.cube}"/></svg>`;
document.querySelectorAll("[data-icon]").forEach(s=>s.outerHTML=icon(s.dataset.icon));
const tag=(action,label,cls="button",symbol="",attr="")=>`<button class="${cls}" data-action="${action}" ${attr}>${symbol?icon(symbol):""}${esc(label)}</button>`;
const num=i=>String(i).padStart(3,"0");
const cap=s=>s?s[0].toUpperCase()+s.slice(1):"";
const title=r=>r?.info?.name||((r?.family==="auto"||!r?.family)?"Next edition":cap(r.family));
const states={ready:"Recipe ready",built:"Prefab · server checked",verified:"Native checks passed",needs_review:"Check incomplete",failed:"Attempt failed",interrupted:"Interrupted",cancelled:"Cancelled",queued:"Queued",working:"In progress"};
const sources={workshop:"Workshop plan",import:"Imported design",rebake:"Fresh bake",codex:"Hosted creator"};
const modes={ride:"Rideable",toggle:"Switch",spring:"Hold & release",latch:"Open & close",index:"Four positions"};
const families={auto:"Director’s choice",nightwatch:"Nightwatch",tidal:"Tidal Claw",bookcart:"Library on Wheels",roadster:"Bicycle",timebird:"Mechanical bird",coffer:"Field case",pump:"Pump",fan:"Desk fan",orrery:"Orrery",toaster:"Toaster",hare:"Running hare",carousel:"Serving carousel",postbox:"Sky Post",beacon:"Coastguard beacon"};
const decisionLabels={keep:"Kept",revise:"Revision queued",pass:"Passed"};
const tabLabels={drawing:["Drawing","draft"],operate:["Action","move"],section:["Cutaway","cube"],mounted:["Rider","move"],still:["In game","view"],movie:["Motion","play"],portrait:["Phone","phone"]};
const pending=r=>data.toReview.includes(r.id);
const offline=CONFIG.initial.offline;
const playground=offline&&CONFIG.initial.playground===true;
const picks=new Set();
const picked=r=>picks.has(r.info.design_sha256);
const dials=r=>r.info?.interaction==="sorter"||!!(data.volumes[r.info?.design_sha256]?.sorter||r.controls?.sorter);
const survey=r=>r.info?.interaction==="sight"||!!(data.volumes[r.info?.design_sha256]?.sight||r.controls?.sight);
const puzzle=r=>survey(r)||dials(r)||!!(data.volumes[r.info?.design_sha256]?.alignment||r.controls?.alignment);
const cart=r=>r.info?.interaction==="cart"||!!(data.volumes[r.info?.design_sha256]?.cart||r.controls?.cart);
const controlName=r=>cart(r)?"Handcart":survey(r)?"Telescope":dials(r)?"Three dials":modes[r.info?.mode];
let data=CONFIG.initial, extra=[], section="home", filter="Latest", selected=0, follow=true;
if(CONFIG.initial.portable&&!CONFIG.initial.editions?.length)filter="Designs";
let view="drawing",back=false,modal="",previous="",galleryKey="",toastTimer,handling=false;
let selection=[], matches=[], browsing=[];
const desk=$("dialog"),panel=$("panel");
const audio=$("audio");
const rows=()=>[...new Map([...extra,...data.items].map(r=>[r.id,r])).values()].sort((a,b)=>b.id-a.id);
const item=id=>rows().find(r=>r.id===id);
const current=()=>item(selected);
const first=()=>rows().find(r=>r.info)||rows()[0];
function route(list){
  if(!browsing.includes(selected))return list;
  const index=new Map(list.map(r=>[r.id,r]));
  return browsing.map(id=>index.get(id)).filter(Boolean);
}
const pref=(key,defaultValue)=>{
  if(offline)return defaultValue;
  try{return localStorage.getItem("factory-"+key)??defaultValue}catch{return defaultValue}
};
const remember=(key,value)=>{try{localStorage.setItem("factory-"+key,value)}catch{}};
let native=pref("native","off")==="on";
let audible=pref("notifications","off")==="on";
if(offline)document.body.classList.add("offline");
if(data.compact)$("angle").hidden=true;
if(playground){
  document.body.classList.add("playground");
  const shelf=data.fortYard?"Fort Yard":"Playground";
  document.title=shelf+" · MatterFactory";
  $("nav-library").innerHTML=icon("grid")+shelf+' <small id="total"></small>';
  document.querySelector("#library h1").textContent=shelf;
  document.querySelector("#library .bar").insertAdjacentHTML("beforeend",
    tag("save-picks","Save picks","button dark","save",'id="savePicks" disabled'));
  document.querySelector("#library .find").insertAdjacentHTML("beforebegin",
    '<p class="play-intro">Try a ride or operate a prop. Open its drawing to see inside and get the Lua. Bookmark your favourites and save your picks before closing. Everything stays on this device.</p>');
  if(data.fortYard){
    document.body.classList.add("fort-yard");
    document.querySelector("#library .play-intro").textContent=
      "Drive the 4×4 or the tank through the gate. Try the horn for a surprise. Select a drawing to look inside or download its Lua recipe. This preview runs offline.";
  }
  if(!location.hash)section="library";
}
let anchor=Number(location.hash.slice(1));
selected=item(anchor)?.id||first()?.id||0;
if(anchor)follow=false;

function toast(text,ms=4300){
  clearTimeout(toastTimer);
  const target=desk.open?$("panel-error"):$("toast");
  if(!target)return;
  target.textContent=text;target.hidden=false;
  if(target.id==="toast")toastTimer=setTimeout(()=>target.hidden=true,ms);
  else target.scrollIntoView({block:"nearest"});
}
const describe=r=>r.info?.pilot?"Workshop pilot":r.station?"Design team · "+cap(r.station):r.maker?.model||(sources[r.author]||"Workshop");
function choose(i,autofollow=false,angle="drawing"){
  if(!item(i))return;
  if(autofollow||!browsing.includes(i))browsing=[];
  selected=i;follow=autofollow;
  view=angle==="above"?"section":angle==="rear"?"drawing":angle;
  back=angle==="above"||angle==="rear";section="home";previous="";
  audio.pause();
  try{history.replaceState(null,"","#"+i)}catch{}
  paint();
}
function mediaHTML(r){
  const files=r.media;
  if(!files[view])view="drawing";
  const altKey=({drawing:files.rear?"rear":"back",section:"above",mounted:"turn",portrait:"landscape",still:"action"})[view];
  const variant=back&&altKey?altKey:view;
  const isDrawing=["drawing","operate","section","mounted"].includes(view),isMovie=view==="movie";
  const alt=esc(title(r)+" · "+variant);
  const poster=files.still||files.drawing;
  const art=isMovie?`<video src="${files.movie}" poster="${poster}" controls playsinline preload="metadata" aria-label="Silent gameplay video"></video>`:
    `<img draggable="false" class="${isDrawing?"sheet":""}" src="${files[variant]||files[view]}" alt="${alt}">`;
  const tools=tag("sound","Hear "+r.info.cue,"tool","sound",'id="listen"')+
       (altKey&&files[altKey]?tag("reverse","","tool round","rotate",`aria-label="${view==="portrait"?"Rotate phone":view==="still"?"Toggle action":view==="section"?"Other cut plane":"Other angle"}" title="${view==="portrait"?"Rotate phone":view==="still"?"Toggle action":view==="section"?"Other cut plane":"Other angle"}"`):"")+
       (document.fullscreenEnabled?tag("expand","","tool round","expand",'aria-label="Full screen" title="Full screen"'):"");
  let tabs=Object.entries(tabLabels).filter(([k])=>files[k]).map(([k,[label,ic]])=>
    tag("tab",label,view===k?"active":"",ic,`data-tab="${k}" aria-pressed="${view===k}"`)).join("");
  const ok=r.status==="verified",incomplete=r.status==="needs_review";
  const marker=({movie:"Silent capture",portrait:"Phone emulation",still:"Virtual Matter 80",section:back?"Horizontal cut":"Vertical cut",operate:"Action drawing",mounted:"Rider drawing"})[view]||states[r.status];
  return `<div class="stage">${art}</div><div class="tools">
    <span class="badgetag ${incomplete?"warm":""}">${icon(ok?"yes":incomplete?"warn":"file")}${esc(marker)}</span><div>${tools}</div></div>
    ${files.still||files.section?`<div class="tabs" role="group" aria-label="Views">${tabs}</div>`:""}`;
}
function drawScene(r,play=false){
  const el=$("scene");
  if(!el)return;
  el.innerHTML=mediaHTML(r);
  el.className="scene "+(["drawing","operate","section","mounted"].includes(view)?"":view==="movie"?"film":"engine");
  if(play&&view==="movie")el.querySelector("video")?.play().catch(()=>{});
}
function focus(r){
  if(!r){
    $("focus").innerHTML=`<div class="empty">${icon("cube")}<h1>Your workbench is clear</h1>
    <p>${offline?"Start MatterFactory to make an edition.":"Turn on the workshop to make the first bike. Each edition comes with editable Lua, a sound set and two drawings."}</p>
    ${!offline?tag("power",data.state.running?"Stop":"Turn on","button hot",data.state.running?"stop":"play"):""}</div>`;
    return;
  }
  if(!r.info||!r.media.drawing){
    $("focus").innerHTML=`<div class="empty">${icon(r.status==="failed"?"warn":"clock")}
      <span class="eyebrow">${esc(describe(r))} · ${num(r.id)}</span><h1>${esc(r.stage)}</h1>
      <p>${esc(r.error||({queued:`This request is waiting for a ${r.author==="codex"?"hosted":"workshop"} session.`,working:"You can review other editions while this one is made."}[r.status]||"This attempt is retained in your library."))}</p>
      ${r.status==="queued"&&!offline?tag("cancel","Cancel request"):""}${tag("library","Browse library","link")}</div>`;
    return;
  }
  const m=r.info,done=r.decision,eligible=["ready","built","verified","needs_review"].includes(r.status),verified=r.status==="verified";
  const canBake=data.native&&data.roomForBake;
  const serverOnly=!offline&&data.native&&data.roomForPrefab&&!canBake&&!r.media.prefab&&eligible;
  const controls=offline||!canBake?`${r.media.movie?tag("film","Watch motion","button dark","play"):tag("volume","Explore in 3D","button dark","cube")}${tag("files","Get files","button","save")}`:
    `${verified?tag("play","Play in Virtual Matter","button dark","play"):
      (data.native&&r.status!=="working"?tag("bake",r.status==="needs_review"?"Retry bake":"Bake in Studio","button dark","cube"):"")}
    ${tag("files","Get files","button","save")}`;
  const verdict=offline?`<div class="review caption">${data.compact?"Recipe collection with preview drawings. Explore in 3D to operate and section the design. Get files includes source and sounds. Native scenes and prefabs stay in the full library.":data.portable?"Unpack the complete archive to view all media. Use Get files to open the Lua recipe or download an available prefab.":"This is the offline gallery. Open MatterFactory.command to play, review or commission another edition."}</div>`:
  eligible?`<div class="review">
    <div class="review-head"><strong>${done?esc(decisionLabels[done]):"Your verdict"}</strong>
    ${done?tag("clear","Undo decision","link","rotate"):tag("note","Add a note","link","note")}</div>
    <textarea class="note" id="note" placeholder="Private note for this edition" aria-label="Private review note" maxlength="1000" hidden></textarea>
    <div class="decisions">
      ${tag("keep",done==="keep"?"Kept":"Keep","button "+(!done||done==="keep"?"keep":""),"check")}
      ${tag("revise","Revise","button "+(done==="revise"?"selected":""),"tune")}
      ${tag("pass","Pass","button "+(done==="pass"?"selected":""),"pass")}
    </div></div>`:`<div class="review caption">${esc(data.state.job===r.id?data.state.stage:r.stage)}</div>`;
  $("focus").innerHTML=`<article class="board"><div id="scene" class="scene"></div>
    <aside><div class="line"><span class="kind"><b class="light"></b>${esc(controlName(r))}</span><span class="idnum">MF / ${num(r.id)}</span></div>
    <h1>${esc(title(r))}</h1><p class="story">${esc(m.story)}</p>
    <div class="meta"><span>${icon("cube")}${m.parts} parts</span><span>${icon("move")}${m.moving} moving</span><span>${icon("sound")}${esc(cap(m.cue))}</span></div>
    <div class="file-buttons">${controls}</div>
    <div class="section-links">${m.mode==="ride"?tag("track",cart(r)?"Push the cart":"Try a ride","link","play"):""}
    ${r.media.movie||!offline&&canBake?tag("volume","Explore in 3D","link","cube"):""}
    ${tag("layers","Inspect materials","link","draft")}</div>${verdict}
    ${serverOnly?tag("prefab","Bake prefab without player","link volume-link","cube"):""}
    <div class="source-line"><span>${esc(describe(r))}${r.parent?` · ${tag("parent","From #"+num(r.parent),"link")}`:""}</span>
    ${tag("details","Build details","link","file")}</div></aside></article>`;
  drawScene(r);
}
function tile(r,angle="drawing"){
  const src=r.media[angle]||r.media.drawing;
  const im=src?`<img loading="lazy" src="${src}" alt="">`:icon(r.status==="failed"?"warn":"clock");
  const symbol=({keep:"bookmark",pass:"pass",revise:"tune"})[r.decision]||({verified:"yes",needs_review:"warn",working:"clock",failed:"warn"})[r.status];
  return `<button data-action="select" data-id="${r.id}" class="card ${r.id===selected?"chosen":""}" aria-label="${esc(title(r))}, ${states[r.status]}">
    <span class="shot">${im}${symbol?`<span class="corner">${icon(symbol)}</span>`:""}</span>
    <span class="tagline"><strong>${esc(title(r))}</strong><small>${num(r.id)} &nbsp;·&nbsp; ${esc(decisionLabels[r.decision]||states[r.status])}</small></span></button>`;
}
function pickButton(r){
  const yes=picked(r),label=yes?"Remove":"Bookmark";
  return tag("pick","","pick-button","bookmark",
    `data-id="${r.id}" aria-pressed="${yes}" aria-label="${label} ${esc(title(r))}" title="${label}"`);
}
function playTile(r){
  const active=cart(r)?"Push":r.info.mode==="ride"?(data.fortYard?"Drive":"Ride"):puzzle(r)?"Play":"Operate";
  return `<article class="play-item">${tile(r)}
    <div class="play-tools">${tag("try",active,"button dark","play",
      `data-id="${r.id}" aria-label="${active} ${esc(title(r))}"`)}${pickButton(r)}</div></article>`;
}
function savePicks(){
  const list=[],seen=new Set();
  for(const r of rows()){
    const key=r.info?.design_sha256;
    if(!picks.has(key)||seen.has(key))continue;
    list.push({id:r.id,name:r.info.name,design_sha256:key});
    seen.add(key);
  }
  if(!list.length){toast("Bookmark a design first.");return}
  const file=JSON.stringify({schema:"matterfactory.picks/1",picks:list},null,2);
  const a=document.createElement("a");
  a.href="data:application/json;charset=utf-8,"+encodeURIComponent(file);
  a.download="MatterFactory-picks.json";
  a.click();
}

function paint(){
  const s=data.state;
  const list=rows();
  const total=Object.values(data.counts).reduce((a,b)=>a+b,0);
  $("total").textContent=total;
  if(playground){
    $("savePicks").disabled=!picks.size;
    $("savePicks").innerHTML=icon("save")+"Save picks"+(picks.size?" · "+picks.size:"");
  }
  $("home").hidden=section!=="home";$("library").hidden=section!=="library";
  for(const n of ["home","library"])$("nav-"+n).classList.toggle("active",section===n);
  $("runbox").classList.toggle("running",s.running);
  if(offline){
    $("runbox").innerHTML='<span id="power"><b class="light"></b>Offline gallery</span>';
    $("brief").hidden=true;
  }else{
    $("status").textContent=s.running?(s.stopping?"Stopping":s.playing?"Playing":"On"):"Off";
    $("start").innerHTML=icon(s.running?"stop":"play")+(s.running?(s.playing?"Close player":"Stop"):"Turn on");
    $("start").disabled=!!s.stopping;
    $("settings").disabled=s.running;
    $("start").title=s.running?"Stop production":"Choose how to make the next editions";
  }
  const notice=$("notice");
  notice.className="";
  if(offline)notice.hidden=true;
  else if(s.running){
    notice.hidden=false;
    const prefix=s.playing?"Virtual Matter":s.author==="codex"?"Hosted creator":s.author==="rebake"?"Studio":"Workshop";
    const note=s.stopping?"Stopping safely after the active step":s.stage;
    const suffix=s.author==="codex"?` · ${s.available} sessions left`:"";
    notice.innerHTML=`<span><b class="light"></b><strong>${prefix}${s.job?" / "+num(s.job):""}</strong> &nbsp; ${esc(note)}${suffix}</span>`+
      (s.stage==="Waiting for reviews"?tag("review-next","Review next","link","arrow"):s.job&&item(s.job)?.info?tag("active","View item","link","right"):"");
  }else if(s.error||data.flow.error||!data.roomForRecipe||native&&!data.roomForBake){
    notice.hidden=false;notice.className="warn";
    const msg=s.error||data.flow.error||(!data.roomForRecipe?"Low disk space. Production paused.":"Not enough disk space for Studio. Recipe-only mode is available.");
    notice.innerHTML=`<span>${esc(msg)}</span>${tag("settings","Settings","link","tune")}`;
  }else if((data.queue.codex||data.queue.workshop)>0){
    notice.hidden=false;
    notice.innerHTML=`<span>${data.queue.workshop||0} workshop requests · ${data.queue.codex||0} hosted briefs waiting</span>${tag("settings","Run settings","link","tune")}`;
  }else notice.hidden=true;
  if(!current())selected=first()?.id||0;
  const r=current();
  const path=route(list);
  const ix=path.findIndex(j=>j.id===selected);
  $("counter").textContent=offline?"Collection":"Review desk";
  $("pending").textContent=offline?`${list.length} editions`:`${data.backlog} to review`;
  $("prev").disabled=ix<0||ix>=path.length-1&&(path!==list||!data.more);
  $("next").disabled=ix<=0;
  if(path!==list)$("counter").textContent=`Selection · ${ix+1} of ${path.length}`;
  const sig=JSON.stringify([r?.id,r?.status,r?.decision,r?.info?.key,r?.stage,!!r?.media.movie,!!r?.media.operate,data.roomForBake,data.roomForPrefab]);
  if(previous!==sig&&section==="home"){
    previous=sig;
    focus(r);
  }
  const angle=$("angle").value,query=$("query").value.trim().toLowerCase();
  const cardsKey=JSON.stringify([selected,filter,section,query,angle,selection,data.editions,list.map(j=>[j.id,j.status,j.decision,j.info?.key,j.media.operate])]);
  if(cardsKey!==galleryKey){
    galleryKey=cardsKey;
    // The workbench shows the latest successful compilation for a given recipe.
    const distinct=[],seen=new Set();
    for(const j of list){
      if(!j.info||seen.has(j.info.design_sha256))continue;
      seen.add(j.info.design_sha256);distinct.push(j);
    }
    $("shelf").innerHTML=distinct.length?`<div class="shelf-head"><h2>Recent editions</h2>${tag("library","View library","link","grid")}</div><div class="rail">${distinct.slice(0,12).map(j=>tile(j)).join("")}</div>`:"";
    const latest=new Set(data.editions);
    const filters={"Latest":r=>latest.has(r.id),"Designs":()=>true,"To review":pending,"Prefabs":r=>!!r.media.prefab,"Player checked":r=>r.status==="verified","Kept":r=>r.decision==="keep","Queue":r=>["queued","working"].includes(r.status),"Passed":r=>r.decision==="pass","Issues":r=>["failed","needs_review","interrupted"].includes(r.status)||r.controls?.passed===false||r.fit?.passed===false||r.sweep?.warnings?.length||r.stock?.thin?.length||r.stock?.unlinked?.length||r.stock?.empty?.length,"All attempts":()=>true};
    const tabs=data.compact?["Latest","Designs"]:data.portable?["Latest","Designs","Prefabs","Player checked"]:["Latest","Designs","Prefabs","Player checked","Kept","Issues","All attempts"];
    filters.Rides=r=>r.info?.mode==="ride";
    filters.Puzzles=puzzle;
    filters.Picks=picked;
    const buttons=data.fortYard?["Latest","Rides","Picks"]:playground?["Latest","Rides","Puzzles","Picks"]:
      Object.keys(filters).filter(k=>!offline||tabs.includes(k));
    if(selection.length){
      filters.Selection=()=>true;
      buttons.unshift("Selection");
    }
    $("filters").innerHTML=buttons.map(k=>tag("filter",playground&&k==="Latest"?"All":k,
      k===filter?"active":"","",`data-filter="${k}" aria-pressed="${k===filter}"`)).join("");
    const group=filter==="Selection"?selection.map(id=>list.find(r=>r.id===id)).filter(Boolean):
      filter==="Designs"?distinct:list;
    const visible=group.filter(filters[filter]).filter(r=>{
      if(!query)return true;
      const text=[num(r.id),title(r),describe(r),r.info?.story,r.info?.cue,r.info?.mode,controlName(r),...Object.keys(r.inspection?.materials||{})].join(" ").toLowerCase();
      return query.split(/\s+/).every(word=>text.includes(word));
    });
    matches=visible.map(r=>r.id);
    $("matches").textContent=visible.length+(visible.length===1?" result":" results");
    $("cards").innerHTML=section==="library"?(visible.map(j=>playground?playTile(j):tile(j,angle)).join("")||'<div class="empty"><p>No matching editions in this selection.</p></div>'):"";
    $("older").hidden=!data.more||offline;
  }
  $("footer").textContent=offline?"MatterFactory · Personal collection":(s.running&&s.author==="codex"?"Hosted subscription":"Workshop · No model on this Mac")+"   /   "+data.freeGB+" GB free";
}
function dialog(name,label,html){
  modal=name;
  const tool=({track:"ride",volume:"view",layers:"layers"})[name];
  if(tool)try{history.replaceState(null,"","#"+tool+"-"+selected)}catch{}
  $("dialog-title").textContent=label;
  panel.innerHTML=html+'<div role="alert" id="panel-error" class="warning" hidden></div>';
  if(!desk.open)desk.showModal();
  desk.scrollTop=0;
}
function close(){desk.close();modal=""}
let releaseVolume=null;
function disposeVolume(){
  if(releaseVolume){releaseVolume();releaseVolume=null;audio.pause()}
  desk.classList.remove("wide","track");
}
async function ridePreview(r){
  if(r.info?.mode!=="ride")throw Error("Choose a rideable design.");
  const design=offline?data.volumes[r.info.design_sha256]:await read("/volume/"+r.id);
  if(!design?.fit)throw Error("The ride preview is unavailable in this collection.");
  audio.pause();
  document.querySelector("#scene video")?.pause();
  disposeVolume();
  desk.classList.add("wide","track");
  dialog("track",title(r),`<div id="rideRoom" role="group" aria-label="Ride preview">
    <canvas id="testTrack" tabindex="0" aria-label="Drag to look around. Walk or drive with the stick or WASD. E to ride or step off. J sounds the cue. O changes view. Hold Space to brake. R resets."></canvas>
    <div class="track-tools">
      <button id="trackView" title="Change camera (O)">Overview</button>
      <button id="trackReset" title="Reset the preview (R)">Reset</button>
      <button id="trackSound" aria-pressed="false" title="Rolling and switch sounds (M)">Ride FX off</button>
    </div>
    <div class="ride-meter"><span id="velocity">On foot</span><span id="odometer">0.0 m</span></div>
    <div id="steerPad" role="group" aria-label="Movement stick. Drag forward to move and sideways to steer."><div id="knob"></div></div>
    <div class="ride-actions">
      <button id="trackCue" title="Play cue (J)">${icon("sound")}${esc(cap(r.info.cue))}</button>
      <button id="holdBrake" title="Hold to brake (Space)">Brake</button>
      <button id="board" title="Ride or step off (E)">Ride</button>
    </div>
    <div class="ride-legend">
      <strong>Ride preview</strong><span>Drag to look</span><span>WASD move · E ride · Space brake · O view · J cue · R reset</span>
    </div>
  </div>`);
  if(design.cart){
    $("rideRoom").setAttribute("aria-label","Handcart preview");
    $("testTrack").setAttribute("aria-label","Drag to look. E takes or releases the handle. Use the stick or WASD to walk or push. Reverse with S. J operates the parked display. Hold Space to brake. O changes view and R resets.");
    $("steerPad").setAttribute("aria-label","Push forward, reverse or turn using the walking stick");
    $("trackCue").title="Open or close the display while stopped (J)";
    $("board").title="Take or release the rear handle (E)";
    const caption=$("rideRoom").querySelector(".ride-legend");
    caption.querySelector("strong").textContent="Handcart";
    caption.lastElementChild.textContent="WASD walk · E push · Space brake · O view · J display · R reset";
  }
  try{
    const course=data.fortYard,extent=course?.rides[r.info.design_sha256];
    const gate=extent?{...data.volumes[course.gate],extent}:null;
    if(gate){
      $("rideRoom").setAttribute("aria-label","Fort Yard driving preview");
      $("testTrack").setAttribute("aria-label","Drive through the gate. E boards, W drives, S reverses, A and D steer. J sounds the horn. Space brakes, O changes view and R resets.");
      $("steerPad").setAttribute("aria-label","Move forward or back, steer left and right");
      const caption=$("rideRoom").querySelector(".ride-legend");
      caption.querySelector("strong").textContent="Fort Yard";
      const motion=design.parts.some(p=>p.id==="turret")?"turret":"wipers";
      $("trackCue").title="Sound the horn and move the "+motion+" (J)";
      caption.lastElementChild.textContent="WASD drive · E ride · Space brake · O view · J "+motion+" · R reset";
    }
    releaseVolume=RideView.mount($("rideRoom"),design,CONFIG.actor,r.media,gate);
  }catch(e){
    disposeVolume();
    dialog("details",title(r),`<p>${esc(e.message)}</p>`);
  }
}
async function explore(r,bookmark=""){
  const design=offline?data.volumes[r.info.design_sha256]:await read("/volume/"+r.id);
  if(!design)throw Error("This edition has no validated interactive recipe.");
  audio.pause();
  document.querySelector("#scene video")?.pause();
  disposeVolume();
  desk.classList.add("wide");
  dialog("volume",title(r),`<div class="volume">
    <div class="orbit"><canvas id="scope" tabindex="0" aria-label="Drag to rotate. Use the arrow keys to orbit."></canvas>
      <div class="scope-zoom"><button id="far" aria-label="Zoom out">−</button><button id="near" aria-label="Zoom in">+</button></div>
      ${design.sight?'<button class="button ocular" id="ocular" aria-pressed="false">Through scope</button><span id="reticle" hidden aria-hidden="true"></span>':""}
      <span class="scope-info">Recipe preview · 76 samples/m</span>
      <span id="cells"></span>
    </div>
    <div class="instruments">
      <div class="testdrive"><button class="button dark" id="operate">Operate</button>
        <button class="button" id="cue">${icon("sound")}${esc(cap(r.info.cue))}</button>
        <button class="button" id="restore">${icon("rotate")}Reset</button></div>
      ${design.alignment||design.sorter||design.sight?'<output class="match-score" id="roundScore" aria-live="polite">Ready · 0 attempts</output>':""}
      <button id="inspectTravel" class="button study-switch" aria-controls="studyPanel" aria-expanded="false">Inspect motion</button>
      <div id="studyPanel" hidden>
        <div class="travel-heading"><select id="trackSelect" aria-label="Movement"></select>
          <output id="poseLabel" for="seek"></output>
        </div>
        <input id="seek" type="range" min="0" max="1000" step="1" value="500" aria-label="Position in motion">
        <div class="pose-actions">
          <button id="previousPose" aria-label="Back one percent">−</button>
          <button id="nextPose" aria-label="Forward one percent">+</button>
          <button id="playPose" aria-pressed="false">Play</button>
          <button id="bookmarkPose">Link pose</button>
        </div>
        <input id="poseAddress" aria-label="Link to this pose" type="text" readonly hidden>
        <p>${design.sight||design.sorter?"Preview the unlocked mechanism. ":design.alignment?"Scoring is paused. ":""}Drag the slider to follow the parts. The controls keep their place.</p>
      </div>
      <p id="liveStory">${esc(r.info.story)}</p>
      <div class="scope-select">
        <label>Part<select id="piece"><option value="">All parts</option></select></label>
        <label>Material<select id="substance"><option value="0">All materials</option></select></label>
      </div>
      <p id="stockSummary" hidden aria-live="polite"></p>
      <label class="slice">Cross-section <output id="mm" for="depth"></output></label>
      <div class="scope-slider"><select id="plane" aria-label="Cut direction"><option value="z">Depth</option><option value="x">Width</option><option value="y">Height</option></select><input id="depth" type="range" min="0" max="1000" value="1000" aria-label="Position of the cut"></div>
      ${design.sight?"<p>Pan (E) and Tilt (J) move one step, reversing at each end. Use Through scope (O) to find a star in the sights. Score three different stars to release the mechanism.</p>":""}
      <p>Drag to turn. Pinch or scroll to zoom. Cut faces are striped. Each cut stays with its part during motion.</p>
      <label class="check scope-note"><input type="checkbox" id="foley"> Play mechanism sounds</label>
      <p class="scope-note">This drawing uses the recipe’s joints and materials. ${design.cart?"This view opens the parked display. ":design.mode==="ride"?"The wheels turn in place. ":""}In-game checks appear separately.</p>
    </div></div>`);
  const loop=new Audio(),click=new Audio();
  loop.loop=true;loop.volume=.26;click.volume=.38;
  const halt=()=>{loop.pause();click.pause()};
  $("foley").onchange=()=>{if(!$("foley").checked)halt()};
  const stop=Volume.mount($("scope"),design,{
    study:{id:r.id,bookmark,halt:()=>{halt();audio.pause()},
      live:[$("operate").parentElement,$("roundScore"),$("liveStory"),$("foley").parentElement].filter(Boolean),
      toggle:$("inspectTravel"),panel:$("studyPanel"),track:$("trackSelect"),readout:$("poseLabel"),
      seek:$("seek"),minus:$("previousPose"),plus:$("nextPose"),play:$("playPose"),link:$("bookmarkPose"),address:$("poseAddress")},
    action:$("operate"),cue:$("cue"),reset:$("restore"),part:$("piece"),material:$("substance"),
    in:$("near"),out:$("far"),mm:$("mm"),axis:$("plane"),depth:$("depth"),count:$("cells"),
    ocular:$("ocular"),crosshair:$("reticle"),
    survey:(s,signal)=>{
      const label=$("roundScore"),az=Math.round(s.az*48),el=Math.round(s.el*36);
      const text=s.won?(s.grant<1?"3/3 stars · Launching":"Survey complete · Reset to replay"):
        s.found+"/3 stars · "+(az>0?"Right ":az<0?"Left ":"")+Math.abs(az)+"° · Up "+el+"°"+(s.hit?" · On star":"");
      if(label.textContent!==text){
        label.dataset.win=s.won?"yes":"no";label.textContent=text;
      }
      if(signal&&$("foley").checked&&r.media.sound){
        audio.src=r.media.sound;audio.volume=.58;audio.play().catch(()=>{});
      }
    },
    sort:(s,signal)=>{
      const label=$("roundScore");
      const text=s.won?(s.grant<1?"Matched · Opening":"Delivered! Reset to try again"):
        "Dial "+(s.selected+1)+" · "+(s.active?"Turning":s.aligned+"/3 up");
      if(label.textContent!==text){
        label.dataset.win=s.won?"yes":"no";
        label.textContent=text;
      }
      if(signal&&$("foley").checked&&r.media.sound){
        audio.src=r.media.sound;audio.volume=.58;audio.play().catch(()=>{});
      }
    },
    score:result=>{
      const score=$("roundScore");
      if(!score)return;
      score.dataset.win=result?.win?"yes":"no";
      score.textContent=!result?"Ready · 0 attempts":result==="moving"?"In motion":
        `${result.win?"Match!":"Miss"} · ${result.hit}/${result.total} aligned · ${result.wins}/${result.attempts} won`;
      if(result?.win&&$("foley").checked&&r.media.sound){
        audio.src=r.media.sound;audio.volume=.58;audio.play().catch(()=>{});
      }
    },
    engage:(active,amount)=>{
      if(!$("foley").checked)return;
      if(r.media.click&&(active||design.mode!=="spring")){
        click.src=r.media.click;click.play().catch(()=>{});
      }
      if((active||amount>0)&&r.media.mechanism&&(r.info.audio?.mechanism||["toggle","ride"].includes(design.mode))){
        if(!loop.src)loop.src=r.media.mechanism;
        loop.play().catch(()=>{});
      }
    },
    speed:(amount,active)=>{
      if((active&&(design.cart||["spring","latch"].includes(design.mode))&&amount===1)||(!active&&amount===0))loop.pause();
      if(!loop.paused)loop.playbackRate=.63+amount*.87;
    },
    hear:()=>{audio.src=r.media.sound;audio.volume=.58;audio.play().catch(()=>toast("Audio playback is unavailable."))}
  });
  if(r.stock){
    const showStock=()=>{
      const piece=$("piece").value,material=$("substance"),index=material.selectedIndex;
      const layers=piece?r.stock.parts[piece]?.composition:r.stock.materials;
      const selected=index?material.options[index].text.toLowerCase():"";
      const group=selected?[layers?.[selected]].filter(Boolean):Object.values(layers||{});
      const count=group.reduce((n,layer)=>n+layer.cells,0);
      const inner=group.reduce((n,layer)=>n+layer.inner,0);
      const info=$("stockSummary");
      info.hidden=!piece&&!selected;
      info.textContent=count?`Whole selection at ${r.stock.density}/m · ${inner.toLocaleString()} of ${count.toLocaleString()} cells have the same material on all six sides.`:"This part contains no sampled cells of that material.";
    };
    $("piece").addEventListener("change",showStock);
    $("substance").addEventListener("change",showStock);
    $("restore").addEventListener("click",showStock);
    showStock();
  }
  releaseVolume=()=>{halt();stop()};
  if(bookmark)try{history.replaceState(null,"","#view-"+r.id+"?"+bookmark)}catch{}
}
const facts=items=>`<dl>${items.map(([a,b])=>`<div><dt>${esc(a)}</dt><dd>${esc(b)}</dd></div>`).join("")}</dl>`;
const explain=(heading,body)=>`<div class="block"><h3>${esc(heading)}</h3><p>${esc(body)}</p></div>`;
const options=(all,chosen)=>Object.entries(all).map(([v,n])=>`<option value="${esc(v)}" ${chosen===v?"selected":""}>${esc(n)}</option>`).join("");
const select=(id,label,all,chosen)=>`<label>${esc(label)}<select id="${id}">${options(all,chosen)}</select></label>`;
const check=(id,label,caption,on=false)=>`<label class="check"><input type="checkbox" id="${id}" ${on?"checked":""}><span>${esc(label)}<small class="caption">${esc(caption)}</small></span></label>`;
function inventoryTable(test,part){
  if(!test?.inventory?.length)return "";
  const cells=test.composition.density**3;
  const materials=new Map();
  for(const [id,m,n,amount] of test.inventory){
    if(part&&part!==id)continue;
    const row=materials.get(m)||{grid:0,native:0};
    row.grid+=n*1e6/cells;
    row.native+=amount*1e6;
    materials.set(m,row);
  }
  const values=[...materials].sort((a,b)=>b[1].native-a[1].native);
  const number=v=>v>0&&v<.005?"<0.005":v.toLocaleString(undefined,{maximumFractionDigits:2});
  const row=(name,a,b)=>`<tr><th scope="row">${esc(name)}</th><td>${esc(number(a))}</td><td>${esc(number(b))}</td></tr>`;
  const total=k=>values.reduce((sum,[,v])=>sum+v[k],0);
  const label=part?part.replaceAll("_"," "):"all parts";
  return `<table><caption>${esc(cap(label))} · cm³</caption>
    <thead><tr><th scope="col">Material</th><th scope="col">Recipe</th><th scope="col">Studio</th></tr></thead>
    <tbody>${values.map(([k,v])=>row(cap(k),v.grid,v.native)).join("")}</tbody>
    <tfoot>${row("Total",total("grid"),total("native"))}</tfoot></table>
    <p>These are whole volumes. Choose a part to isolate it. The cut and measuring line above do not change the totals. Recipe estimates use ${test.composition.density} samples per metre. Studio counted the materials removed from a separate copy after reload.</p>`;
}
async function inspectLayers(r,bookmark=""){
  const design=offline?data.volumes[r.info.design_sha256]:await read("/volume/"+r.id);
  if(!design)throw Error("The validated recipe is missing.");
  audio.pause();
  document.querySelector("#scene video")?.pause();
  disposeVolume();
  desk.classList.add("wide");
  const parts={"":"All parts"};
  for(const p of design.parts)parts[p.id]=p.id.replaceAll("_"," ");
  const planes={xyz:"Front · up",zyx:"End · up",xzy:"Top · depth",yxz:"Front · across",zxy:"Top · across",yzx:"End · depth"};
  const walls=r.test?.walls?.sections||[],choices={"":"Choose a measured cut"};
  walls.forEach((s,i)=>choices["w"+i]=parts[s.part]+" · "+s.axis.toUpperCase()+" · cut "+s.cut);
  let pair=null;
  dialog("layers",title(r),`<div class="section-lab">
    <div class="bench-plan">
      <div class="scope-select">${select("orientation","Section · measure",planes,"xyz")}${select("sectionPart","Part",parts,"")}</div>
      <div class="drawing-grid">
        <canvas id="cutSheet" width="1200" height="760" tabindex="0" aria-label="Move the measuring line by dragging or using the left and right arrow keys"></canvas>
      </div>
      <div class="section-depth">
        <label for="cutOffset" id="position"></label>
        <input id="cutOffset" type="range" min="0" max="2000" step="1" value="1000">
        <button id="sampleLayers" class="button slim">Find layers</button>
      </div>
      <p>Move the slider to cut deeper. Drag the orange line to measure a different stack. Find layers suggests a slice through several materials.</p>
      ${walls.length?`<div class="wall-tool">${select("wallSample","Inside walls measured in Studio",choices,"")}
        <p id="wallReadout" aria-live="polite"></p></div>`:""}
      <div class="cut-link">
        <button id="cutBookmark" class="link" type="button">${icon("bookmark")}Link this cut</button>
        <input id="cutAddress" type="text" readonly hidden aria-label="Address of this cut">
      </div>
      ${r.test?.inventory?.length?' <details class="volume-book"><summary>Compare Studio volumes</summary><div id="volumeTable"></div></details>':""}
    </div>
    <div class="bench-profile">
      <div class="line"><strong>Material layers</strong><span id="locus"></span></div>
      <p id="measurement" aria-live="polite"></p>
      <div id="strata" tabindex="0" aria-label="From top to bottom"></div>
      <p>Calculated from the exact brush shapes at rest. Dimensions are rounded. Studio’s voxel grid can change thin layers, edges and gaps. ${esc(r.info.caveat)}</p>
    </div></div>`);
  const canvas=$("cutSheet"),ctx=canvas.getContext("2d");
  const page=document.createElement("canvas");
  const W=page.width=canvas.width,H=page.height=canvas.height;
  const ink=page.getContext("2d");
  let scene,x,z,scale,left,top;
  const mm=n=>(Math.round(n*10000)/10).toLocaleString(undefined,{maximumFractionDigits:1})+" mm";
  const extent=i=>scene.hi[i]-scene.lo[i];
  const X=v=>left+(v-scene.lo[0])*scale;
  const Y=v=>top+(scene.hi[1]-v)*scale;
  function draw(){
    ink.fillStyle="#f3f1e8";ink.fillRect(0,0,W,H);
    ink.fillStyle="#d8d9d0";
    const gap=[.002,.005,.01,.025,.05,.1,.2,.5,1].find(n=>n*scale>46)||1;
    for(let i=X(0)%(gap*scale);i<W;i+=gap*scale)
      for(let j=Y(0)%(gap*scale);j<H;j+=gap*scale)ink.fillRect(i-1.6,j-1.6,3.2,3.2);
    for(let i=Math.floor(left);i<W-left;i++){
      const u=scene.lo[0]+(i+.5-left)/scale;
      for(const row of Layers.measure(scene,u,z)){
        if(!row.layers.length)continue;
        const k=row.layers.at(-1), y=Y(row.b),h=(row.b-row.a)*scale;
        ink.fillStyle="#"+k.color;ink.fillRect(i,y,1,h);
        ink.fillStyle="#16363777";ink.fillRect(i,y,1,Math.min(1.7,h));
        if(row.layers.length>1&&i%7<3){ink.fillStyle="#c8346e";ink.fillRect(i,y,1,h)}
      }
    }
    const typeSize=Math.max(22,Math.min(42,Math.round(13*W/Math.max(1,canvas.clientWidth))));
    ink.fillStyle="#374f4c";ink.font=typeSize+"px ui-monospace, monospace";
    ink.fillText(scene.order[1].toUpperCase()+" ↑",24,typeSize+8);
    ink.textAlign="right";
    ink.fillText(scene.order[0].toUpperCase()+" →",W-24,H-16);
    ink.textAlign="left";
    ink.fillText("Grid "+mm(gap),24,H-16);
    $("position").textContent=scene.order[2].toUpperCase()+"  "+mm(z);
    profile();
  }
  function cursor(row){
    ctx.drawImage(page,0,0);
    const i=X(x);
    if(row){
      ctx.fillStyle="#ffffffaa";ctx.fillRect(0,0,W,H);
      ctx.drawImage(page,0,Y(row.b),W,(row.b-row.a)*scale,0,Y(row.b),W,(row.b-row.a)*scale);
    }
    ctx.fillStyle="#fff";ctx.fillRect(i-4,20,8,H-40);
    ctx.fillStyle="#db4b16";ctx.fillRect(i-2,20,4,H-40);
    for(const y of [20,H-20]){
      ctx.beginPath();ctx.arc(i,y,13,0,2*Math.PI);ctx.fill();
    }
    if(row)ctx.fillRect(i-12,Y(row.b),24,Math.max(3,(row.b-row.a)*scale));
  }
  function profile(){
    cursor();
    $("cutAddress").hidden=true;
    const rows=Layers.measure(scene,x,z).reverse();
    const used=rows.filter(s=>s.layers.length),sum=used.reduce((n,s)=>n+s.b-s.a,0);
    $("locus").textContent=scene.order[0].toUpperCase()+"  "+mm(x);
    $("measurement").textContent=used.length?mm(sum)+" solid · "+mm(rows[0].b-rows.at(-1).a-sum)+" open":"No material here. Try another line.";
    const box=$("strata");
    box.innerHTML=rows.map(({a,b,layers})=>{
      const name=layers.map(l=>cap(l.material)).join(" + ")||"Air gap";
      const owner=layers.map(l=>l.id.replaceAll("_"," ")).join(" + ");
      const thickness=b-a<.00005?"<0.1 mm":mm(b-a);
      return `<button type="button" class="stratum ${!layers.length?"void":layers.length>1?"overlap":""}">
        <i></i><span>${esc(name)}<small>${layers.length>1?"Overlap · ":""}${esc(owner)}</small></span><b>${esc(thickness)}</b></button>`;
    }).join("");
    Array.from(box.children).forEach((el,i)=>{
      if(rows[i].layers.length)el.firstElementChild.style.backgroundColor="#"+rows[i].layers[0].color;
      if(pair&&!rows[i].layers.length){
        const centre=pair.point["xyz".indexOf(pair.axis)];
        if(rows[i].a<centre&&centre<rows[i].b){
          el.classList.add("measured");
          el.querySelector("small").textContent="Studio · "+mm(pair.actual_m);
          box.scrollTop+=el.getBoundingClientRect().top-box.getBoundingClientRect().top-box.clientHeight/3;
        }
      }
      el.onpointerenter=el.onfocus=el.onclick=()=>cursor(rows[i]);
      el.onpointerleave=el.onblur=()=>cursor();
    });
  }
  function chooseWall(target){
    pair=target;
    if(!$("wallSample"))return;
    if(!pair){
      $("wallSample").value="";
      $("wallReadout").textContent="";
      return;
    }
    $("orientation").value={x:"yxz",y:"xyz",z:"xzy"}[pair.axis];
    $("sectionPart").value=pair.part;
    const facing=pair.materials[0]===pair.materials[1]?"two "+pair.materials[0]+" walls":pair.materials.join(" and ");
    $("wallReadout").textContent=`Drawing ${mm(pair.width_m)} · Studio ${mm(pair.actual_m)} between ${facing}. Studio measured this part alone. Another part can occupy this space.`;
  }
  function suggest(target=null,location=null){
    chooseWall(target);
    if($("volumeTable"))$("volumeTable").innerHTML=inventoryTable(r.test,$("sectionPart").value);
    scene=Layers.prepare(design,$("orientation").value,$("sectionPart").value);
    scale=Math.min((W-106)/extent(0),(H-108)/extent(1));
    left=(W-scale*extent(0))/2;top=(H-scale*extent(1))/2;
    if(pair){
      x=pair.point["xyz".indexOf(scene.order[0])];
      z=pair.point["xyz".indexOf(scene.order[2])];
    }else if(location&&[location.x,location.z].every((v,k)=>
      Number.isFinite(v)&&v>=scene.lo[k*2]-1e-8&&v<=scene.hi[k*2]+1e-8)){
      ({x,z}=location);
    }else{
      ({x,z}=Layers.find(scene));
      if(location)toast("The saved cut was outside this part. Showing a suggested slice.");
    }
    $("cutOffset").value=Math.round((z-scene.lo[2])/extent(2)*2000);
    draw();
  }
  function move(value){
    if(pair)chooseWall(null);
    x=Math.max(scene.lo[0],Math.min(scene.hi[0],value));
    profile();
  }
  function point(e){
    const rect=canvas.getBoundingClientRect();
    move(scene.lo[0]+((e.clientX-rect.left)*W/rect.width-left)/scale);
  }
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);point(e)};
  canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId))point(e)};
  canvas.onkeydown=e=>{
    if(["ArrowLeft","ArrowRight"].includes(e.key)){
      e.preventDefault();move(x+(e.key==="ArrowLeft"?-1:1)*(e.shiftKey?.01:.001));
    }
  };
  $("cutOffset").oninput=e=>{
    if(pair)chooseWall(null);
    z=scene.lo[2]+Number(e.target.value)*extent(2)/2000;
    draw();
  };
  $("orientation").onchange=$("sectionPart").onchange=$("sampleLayers").onclick=()=>suggest();
  if($("wallSample"))$("wallSample").onchange=e=>suggest(e.target.value?walls[Number(e.target.value.slice(1))]:null);
  $("cutBookmark").onclick=()=>{
    const url=new URL(location.href);
    const trim=n=>Number(n.toFixed(9));
    const q=pair?{wall:$("wallSample").value}:
      {part:$("sectionPart").value,order:scene.order,at:trim(x),depth:trim(z)};
    url.hash="layers-"+r.id+"?"+new URLSearchParams(q);
    const box=$("cutAddress");
    box.value=url.href;box.hidden=false;box.select();
  };
  const q=new URLSearchParams(bookmark);
  const part=q.get("part")||"",order=q.get("order"),w=q.get("wall");
  if(w&&Object.hasOwn(choices,w)){
    $("wallSample").value=w;
    suggest(walls[Number(w.slice(1))]);
  }else if(Object.hasOwn(planes,order)&&Object.hasOwn(parts,part)&&q.get("at")&&q.get("depth")){
    $("orientation").value=order;
    $("sectionPart").value=part;
    suggest(null,{x:Number(q.get("at")),z:Number(q.get("depth"))});
  }else{
    suggest();
    if(bookmark)toast("Unknown cut. Showing a suggested slice.");
  }
  if(bookmark)try{history.replaceState(null,"","#layers-"+r.id+"?"+bookmark)}catch{}
  const resize=new ResizeObserver(()=>{if(canvas.isConnected&&desk.open)draw()});
  resize.observe(canvas);
  releaseVolume=()=>resize.disconnect();
}
function files(r){
  const sections={
    prefab:["Native object","Reusable prefab, editable voxel parts, Lua and audio","cube"],
    scene:["Playable scene","The full test scene with camera, controls and player","play"],
    recipe:["Lua recipe","Builder, interaction, motion, audio, design and guide","code"],
    section:["Cutaway","Vertical section through the rest pose","cube"],
    above:["Inside view","Horizontal section through the rest pose","cube"],
    operate:["Action drawing","Kinematic preview of moving parts","move"],
    mounted:["Mounted drawing","Rider at rest","move"],
    turn:["Turning drawing","Rider mid-corner","move"],
    design:["Design JSON","Editable data for a new edition","file"],
    movie:["In-game clip","Silent recording of the desktop player","film"],
    sound:["Sound cue",cap(r.info.cue)+" · Ogg Vorbis","sound"],
    click:["Switch sound",cap(r.info.audio?.click||"click")+" · Ogg Vorbis","sound"],
    mechanism:["Mechanism loop",cap(r.info.audio?.mechanism||(r.info.mode==="ride"?"wheel":"motor"))+" · Ogg Vorbis","sound"]
  };
  const links=Object.entries(sections).filter(([k])=>r.media[k]).map(([k,[name,label,symbol]])=>{
    const ext=({sound:"ogg",click:"ogg",mechanism:"ogg",movie:"mp4",design:"json",section:"png",above:"png",operate:"png",mounted:"png",turn:"png"})[k]||"zip";
    return `<a class="file-link" href="${r.media[k]}" download="MF-${num(r.id)}-${k}.${ext}">${icon(symbol)}<span><strong>${esc(name)}</strong><small>${esc(label)}</small></span>${icon("save")}</a>`;
  }).join("");
  dialog("files","Get files",`<p>${esc(title(r))} · MF ${num(r.id)}</p>${links}
    <p>${r.media.scene?"Use the object or the full scene in a clean Virtual Matter 80 project. Preserve the Montage paths and sidecars. The Lua recipe includes Use.md.":r.media.prefab?"This prefab passed the Studio server checks. Player input and audio playback remain untested. Keep the Montage paths and sidecars.":"A Studio bake can provide the editable prefab. The playable scene requires separate guest checks."}</p>`);
}
function method(flow=data.flow){
  if(flow.error){dialog("method","Workflow",`<div class="warning">${esc(flow.error)}</div>`);return}
  const b=flow.best,rt=flow.runtime;
  const props=flow.prop;
  const score=s=>`${s.win} wins · ${s.tie} tied · ${s.loss} losses`;
  dialog("method","MatterBench workflow",`
    <div class="block"><span class="eyebrow">Current hosted recommendation</span><h2>${esc(b.model)}</h2>
    <p>${esc(b.harness)} · ${esc(b.effort)} effort · ${b.verified} of ${b.total} checks across ${b.coverage} briefs</p></div>
    ${facts([["Observed world guide",flow.observed.join(", ")||"Unspecified"],["Guide index trial",flow.guide+" · "+flow.guideCounts.join("/")],["Guide trial branch",flow.guideSource||"Archived"],["Benchmark build",b.build],["Local Studio target",rt.server],["Guest",rt.client+" · WASM"],["Platform",rt.branch],["Studio revision",rt.revision.slice(0,12)]])}
    ${explain("What gets used","The workshop compiles original parametric designs with no inference. Hosted batches use the recommendation above after you authorize a session limit. The creator gets the separate guide index. The operator waits for settled views. Local bakes use the installed Studio target. This combination has its own version.")}
    ${explain("How it chooses",`Before each job the director checks ${flow.evidence} local MatterBench files. It keeps engine revisions separate and ranks coverage first, then verified fraction and build. ${flow.excluded} attempts without a comparable checklist stay in the record. The index comes from a separate guide trial. New or incompatible hosted settings require a fresh review.`)}
    ${props?`<div class="block"><h3>Prop judging</h3>${facts([["Exterior",score(props.outside)],["Interior",score(props.inside)]])}</div>`:""}
    <details><summary>Comparable configurations</summary>${facts(flow.comparisons.map(t=>[t.model+" · "+t.effort+" · "+t.build,t.verified+"/"+t.total+" · "+t.coverage+" briefs"]))}</details>
    <p>${esc(flow.limits)}</p><p class="mono">Workflow ${esc(flow.revision.slice(0,16))}</p>
    ${offline||data.state.running?"":tag("settings","Production settings","button dark","tune")}`);
}
function motionLog(mode,trace,cart,sight){
  if(!trace?.first||!Number.isInteger(trace.total)||!(trace.step>0))return "";
  const steps=new Map(),seconds=new Map([[trace.total,trace.elapsed]]);
  for(const [name,n] of Object.entries(trace.first).sort(([a,x],[b,y])=>x-y||a.localeCompare(b))){
    if(!steps.has(n))steps.set(n,[]);
    steps.get(n).push(name.replaceAll("_"," "));
    if(trace.firstSeconds)seconds.set(n,trace.firstSeconds[name]);
  }
  const duration=n=>(seconds.get(n)??n*trace.step).toFixed(2)+" s";
  const description=sight?"Panned, tilted, logged three different targets, completed the reward stroke and reset.":cart?"Pushed forward, steered, braked, reversed, opened the display with the wheels locked, let go and closed again.":trace.firstSeconds?"Cycled the first wheel, set every dial, released the carriage and reset.":mode==="index"&&Array.isArray(trace.stops)?
    "Selector positions from zero · "+trace.stops.join(" → "):
    ["latch","spring"].includes(mode)&&Math.abs(trace.closed)<1e-6?
    "Opened and returned in "+trace.frames+" steps each way. The measured slides and swings followed their prescribed travel within 0.1 mm at the pivots.":
    mode==="ride"?"Mounted and drove the duplicate.":"Started the mechanism on the duplicate.";
  return `<h3>Native motion · ${trace.total} steps</h3>
    <p>${esc(description)} ${duration(trace.total)} of simulated time.</p>
    <details><summary>First movement by part</summary>
    <p>Studio measured each joint relative to its carrier on a separate copy. Times show the first step with detectable local motion.</p>
    ${facts(Array.from(steps,([n,names])=>["Step "+n+" · "+duration(n),names.join(", ")]))}</details>`;
}
async function details(r){
  const m=r.info,rt=r.test;
  const ins=r.inspection;
  const control=r.controls;
  const fit=r.fit;
  const rider=fit?`<div class="block"><h3>${cart(r)?"Operator":"Rider"} fit</h3>
    <p>${fit.frames} simulated Lua poses with 48 ${cart(r)?"walking phases":fit.fixed_pads?"travel positions":"pedal phases"} and nine steering settings. The glove centres aim ${fit.hand_height_mm||27} mm above the grip axes. ${cart(r)?"The operator stands behind the bar.":fit.fixed_pads?"Both boots rest on fixed pads.":"The boot soles should reach the pedal tops."} These measurements cover reach and alignment. The drawings can still show contact or clipping.</p>
    ${facts([["Hand target",fit.hand_error_m],...(cart(r)?[]:[["Sole height",fit.sole_error_m],["Foot alignment",fit.lateral_error_m]]),["Limb joints",fit.joint_error_m]].map(([k,v])=>[k,v==null?"Unmeasured":v<.0001?"Within 0.1 mm":(v*1000).toFixed(2)+" mm"]))}
    ${fit.passed?"":'<div class="warning">Check reach, foot support and handle positions.</div>'}
    ${fit.clearance?`<h3>Whole-body clearance</h3>
      <p>${fit.clearance.frames} poses including ${cart(r)?"approach, steering and operating the display":"boarding, steering and the cue"}. Both gloves touched the ${cart(r)?"bar":"steering assembly"} in ${fit.clearance.grip_poses} of 432 ${cart(r)?"walking":"riding"} poses. Checked at 128 samples per metre. Hand contact and single-layer edge contacts are counted separately.</p>
      <p>${fit.clearance.blocked.length?esc("Blocked starting positions skipped · "+fit.clearance.blocked.join(", ")):"Five starting positions tested."}</p>
      <p class="${fit.clearance.passed?"":"warning"}">${fit.clearance.passed?"No deeper contact found in these poses.":esc("Review blocked access and "+fit.clearance.inspect+" possible contacts.")}</p>`:""}</div>`:"";
  const simulated=control?`<div class="block"><h3>Offline Lua test</h3>
    ${control.passed?facts([["Control steps",control.frames],["Parts moved",control.moved+" / "+m.moving],["Sound requests",control.sound_requests]])+
      "<p>Exercised access range, use, cue, release, reset and an independent copy. The test simulates host objects. Player controls, audible sound and actual engine geometry need separate checks.</p>":
      `<div class="warning">${esc(control.reason||control.unavailable||"Incomplete test")}</div>`}</div>`:"";
  const sweep=r.sweep;
  const clearance=sweep?`<div class="block"><h3>Sampled clearance</h3>
    <p>${sweep.poses} poses at ${sweep.density} samples per metre. ${sweep.contacts.length?"Peak shared cells for each pair of parts appear below.":"No shared cells detected between moving parts and their neighbours."} Fine clearances and contacts between poses can be missed. These drawings do not measure collisions in the engine.</p>
    ${sweep.contacts.length?facts(sweep.contacts.map(h=>[h.pair.replaceAll("_"," ").replace("/"," / "),h.peak.toLocaleString()+" cells · "+h.poses+" poses"])):""}
    ${sweep.warnings.map(x=>`<div class="warning">${esc(x)}</div>`).join("")}</div>`:"";
  const stock=r.stock;
  const fine=stock?`<div class="block"><h3>Inside each part</h3>
    <p>These counts use ${stock.density} samples per metre. The first number counts solid centres surrounded on all six sides by the same material in the same part. The second counts every sampled cell of that material. The engine is checked separately.</p>
    ${facts(Object.entries(stock.materials).sort((a,b)=>b[1].cells-a[1].cells).map(([k,v])=>[cap(k),v.inner.toLocaleString()+" / "+v.cells.toLocaleString()]))}
    <p>${Object.keys(stock.parts).length-stock.thin.length} of ${Object.keys(stock.parts).length} parts have a sampled core.${stock.thin.length?" Check thin features on "+esc(stock.thin.join(", ").replaceAll("_"," "))+".":""} Choose a part in the 3D view to inspect its materials.</p>
    ${stock.unlinked.length?`<div class="warning">Check the support for ${esc(stock.unlinked.join(", ").replaceAll("_"," "))}. The drawing found no path to the base across gaps up to ${Math.round(1000*stock.horizon/stock.density)} mm along the axes.</div>`:""}
    ${stock.empty.length?`<div class="warning">Missing solid samples for ${esc(stock.empty.join(", "))}.</div>`:""}
    ${ins?.warnings.length?`<details><summary>Drawing notes at ${ins.density} samples per metre</summary>${ins.warnings.map(x=>`<p>${esc(x)}</p>`).join("")}</details>`:""}
    </div>`:"";
  const layers=fine||(ins?`<div class="block"><h3>Inside the recipe</h3>
    <p>Approximate material samples at ${ins.density} per metre. The first number counts cells surrounded on six sides. The second counts all occupied cells in that material.</p>
    ${facts(Object.entries(ins.materials).sort((a,b)=>b[1]-a[1]).map(([k,v])=>[cap(k),(ins.interior[k]||0).toLocaleString()+" / "+v.toLocaleString()]))}
    <p>Switch between the two cut planes with the rotation button. Hatching marks the cut. The action view is a drawing of the joints at one instant.</p>
    ${ins.warnings.map(x=>`<div class="warning">${esc(x)}</div>`).join("")}</div>`:"");
  const sizes=m.size_m.map(x=>Number(x).toFixed(2)).join(" × ")+" m";
  const measurements=rt?`<div class="block"><h3>After reload</h3>
    ${facts([["Editable volumes",rt.native],["Native ray hits",rt.hits],["Independent second copy",rt.duplicate?"Checked":"Unconfirmed"],
       ...["desktop","portrait","landscape"].map(k=>[k==="desktop"?"Desktop":cap(k)+" emulation",rt.clients[k]?.join("/")||(rt.serverOnly?"Untested":"Incomplete")])])}
    ${motionLog(m.mode,rt.timeline,rt.cart,rt.sight)}
    ${rt.alignment?`<h3>Native challenge · ${rt.alignment.wins} / ${rt.alignment.rounds.length} won</h3>
    <p>Studio compared the rotated marker positions with the awarded results after each stop. The second copy kept its own tally through ${rt.alignment.steps} steps. Reset cleared the score.</p>`:""}
    ${rt.optical?`<h3>Through the barrel</h3>
    <p>${rt.optical.target_hits} rays reached the expected stars. ${rt.optical.wall_hits} more hit the tube at two depths. Largest departure from the recipe was ${(1000*rt.optical.max_error_m).toFixed(2)} mm.</p>`:""}
    ${rt.sight?`<h3>Telescope · ${rt.sight.moves.length} stops</h3>
    <p>Studio compared the barrel’s direction with the three target centres. The survey registered each once, ignored ${rt.sight.repeats} repeat sightings and released the mechanism over ${rt.sight.releaseFrames} steps.</p>`:""}
    ${rt.sorter?`<h3>Delivery puzzle · ${rt.sorter.moves.length} stops</h3>
    <p>Studio measured the three arrows on a separate copy. All three pointed up before the latch released. The carriage ran for ${rt.sorter.releaseFrames} steps and requested one sound. Reset restored the starting combination.</p>`:""}
    ${rt.walls?.summary.tested?`<h3>Interior walls · ${rt.walls.summary.matched} / ${rt.walls.summary.tested}</h3>
      <p>Studio cast two rays from inside each selected cut. The measured wall materials matched. The largest position difference was ${(rt.walls.summary.max_error_m*1000).toFixed(2)} mm. Choose Inspect materials to see each width.</p>`:""}
    ${rt.wallsUnavailable?'<p class="warning">Could not reproduce the saved wall measurements.</p>':""}
    ${rt.cores?.tested?`<h3>Interior samples · ${rt.cores.matched} / ${rt.cores.tested}</h3><p>Studio removed and counted these materials from inside a disposable copy. ${esc(rt.cores.materials.join(", "))}.</p>`:""}
    ${rt.inventoryUnavailable?'<p class="warning">Could not reproduce the saved material totals. Volume measurements are unavailable.</p>':""}
    ${rt.composition?`<h3>Materials by part · ${rt.composition.matched} / ${rt.composition.tested}</h3><p>Studio counted the materials in all ${rt.composition.parts} parts of a disposable copy. The comparison uses the recipe grid at ${rt.composition.density} samples per metre. Choose Inspect materials to compare volumes for each part. Presence alone cannot verify exact boundaries. ${rt.composition.extra.length?esc(rt.composition.extra.length+" additional material occurrences in Studio."):""}</p>`:""}
    <p>${rt.serverOnly?"The server checked motion on an independent copy. No player was opened. Audio playback and player controls remain untested.":"Touch checks use browser emulation. Physical phones are untested. Clips are silent."}</p></div>`:"";
  dialog("details","Build details",`<div class="block"><span class="eyebrow">MF / ${num(r.id)}</span><h2>${esc(m.name)}</h2></div>
    ${facts([["Made by",describe(r)],["Native brushes",m.operations],["Size at rest",sizes],["Lua parsing",m.syntax],["Control",controlName(r)],["Edition key",m.key]])}
    ${(r.error||m.caveat)?`<div class="warning">${esc(r.error||m.caveat)}</div>`:""}${measurements}
    ${r.revision?explain("Changes from #"+num(r.parent),r.revision):""}
    ${!offline&&data.native&&!data.roomForBake?'<p>Full play checks pause below 5 GB of free disk. A server-only prefab bake requires 3 GB.</p>':""}
    ${explain("Controls","WASD moves. "+(survey(r)?"E pans, J tilts and O cycles through the scope and overview.":dials(r)?"E turns the selected wheel, J selects a wheel and O changes the view.":cart(r)?"E takes or releases the handle. J opens or closes the parked display. Space brakes and O changes the view.":"E uses, J plays the cue, O changes the view. On a bike, Space brakes.")+" R resets. On a phone use the stick, drag to look and tap the labelled buttons.")}
    ${simulated}${control?.sight?`<p>Lua checked ${control.sight.stops} stops, three distinct star cues, ${control.sight.repeats} repeat sightings, the deployment and reset on an independent copy.</p>`:""}${control?.cart?`<p>Lua checked both steering directions and reverse. The wheels stayed locked throughout ${control.cart.locked} display steps. Reset restored the parked cart.</p>`:""}${control?.sorter?`<p>Lua tested ${control.sorter.turns} quarter turns on three dials, a single delivery, the sound cue, reset and the independent copy.</p>`:""}${control?.alignment?`<p>Lua scoring test · ${control.alignment.wins} wins in ${control.alignment.attempts} attempts. Checked misses, a successful stop, sound requests, independence and reset.</p>`:""}${rider}${clearance}${layers}<div class="block" id="extra"></div>
    ${tag("files","Get files","button dark","save")}`);
  if(offline)return;
  const info=await read("/item/"+r.id);
  if(modal!=="details"||!$("extra"))return;
  $("extra").innerHTML=`<details><summary>Moving parts and pivots</summary>${facts(info.drives.map(d=>[d.name.replaceAll("_"," "),d.drive.join(" · ")+" / "+d.brushes+" brushes"]))}</details>
    ${info.brief?`<details><summary>Director’s brief and instructions</summary><pre>${esc(info.brief)}</pre></details>`:""}
    ${info.reviews.length?`<details><summary>Private review history</summary>${facts(info.reviews.map(r=>[cap(r.decision),r.note||r.decided.slice(0,10)]))}</details>`:""}
    ${info.creator?`<details><summary>Session receipt</summary><pre>${esc(JSON.stringify(info.creator,null,2))}</pre></details>`:""}
    ${info.flow?`<p>Saved workflow ${esc(info.flow.revision.slice(0,12))} · target ${esc(info.flow.runtime.server)}</p>`:""}`;
}

let makerMode="workshop";
function picker(mode,where){
  return `<div class="picker">${["workshop","codex"].map(m=>tag("maker",m==="workshop"?"Workshop":"Hosted creator",mode===m?"active":"","",`data-mode="${m}" data-where="${where}"`)).join("")}</div>`;
}
function bakeLibrary(){
  const canBake=data.native&&data.roomForPrefab;
  dialog("bake-library","Bake the library",`<p>Build the latest edition of each design, one at a time. Kept designs go first. Passed designs and those marked for revision stay out of this batch.</p>
    ${select("bakeLimit","Maximum recipes",{"1":"One recipe","3":"Three recipes","8":"Eight recipes","25":"25 recipes","100":"100 recipes","1000":"Up to 1,000 recipes"},"3")}
    ${check("keptOnly","Only designs marked Keep","Includes earlier Keep decisions on the same recipe.")}
    ${check("players","Run player checks too",data.roomForBake?"Includes items already built on the server.":"Player checks require more than 5 GB of free disk.")}
    <p>The Studio server builds an editable prefab and tests a second copy. No creator sessions are used. A failure, a stop or low disk space ends the batch. Each attempt keeps its own files.</p>
    ${!canBake?`<p class="warning">Studio needs more than 3 GB free. This disk has ${data.freeGB} GB free.</p>`:""}
    <div class="file-buttons">${tag("settings","Back","button")}${tag("start-bakes","Bake batch","button hot","cube",canBake&&!data.state.running?"":"disabled")}</div>`);
  $("players").disabled=!data.roomForBake;
}
function settings(mode="workshop"){
  makerMode=mode;
  const host=mode==="codex",p=data.flow;
  const cost=host?`<div class="block">
      <span class="eyebrow">Selected by MatterBench</span><h3>${esc(p.best?.model||"Unavailable")}</h3>
      <p>${esc(p.best?.harness)} · ${esc(p.best?.effort)} effort · ${esc(p.guide)}</p></div>
      ${!p.compatible?'<div class="warning">Review the changed workflow before hosted production.</div>':""}
      ${select("budget","Maximum subscription sessions",{"1":"1 session","2":"2 sessions","3":"3 sessions","5":"5 sessions","10":"10 sessions","25":"25 sessions"},"1")}
      ${select("workers","Creators at once",{"1":"One creator","2":"Two in parallel","3":"Three in parallel"},"1")}
      <p>Queued briefs go first (${data.queue.codex||0} waiting). Remaining sessions take new director briefs. Parallel creators share the limit. A failure stops new launches after that group finishes. Unused permission expires.</p>
      ${check("authorize","I authorize this batch on my Codex subscription","This permission expires when the batch stops. No local models run.")}`:
    `${explain("Continuous workshop",`Turn on to vary ${data.families.length} original mechanical designs. Kept families appear more often. Passed families appear less often. The workshop uses no model or subscription.`)}
      ${select("batch","Run length",{"continuous":"Until I stop it","1":"One edition","3":"Three editions","6":"Six editions"},"continuous")}
      <p>Stopping leaves every completed edition in the library.</p>`;
  dialog("settings","Production settings",`${picker(mode,"settings")}${cost}
    ${data.direction?`<p>Next automatic family · <strong>${esc(families[data.direction.family])}</strong> · ${data.direction.votes} recipes rated. A review of a custom design counts toward its interaction type. Queued requests take priority.</p>`:""}
    ${select("slots","Pause after this many additional unreviewed designs",{"4":"4 designs","8":"8 designs","16":"16 designs","32":"32 designs","64":"64 designs"},host?"32":pref("slots","8"))}
    ${check("bake", "Bake and test in Virtual Matter", data.native?(data.roomForBake?"Runs Studio and the guest locally, one at a time.":"Paused below 5 GB of free disk space.")+" "+data.freeGB+" GB free.":"Requires the private Virtual Matter Studio installation.",native&&data.roomForBake)}
    ${!data.roomForRecipe?'<p class="warning">Production is paused below 650 MB of free space. You can still review, queue and download.</p>':""}
    ${check("notify","Notify me for each new edition","Browser notifications while the review room is open. No messages leave this device.",audible)}
    ${data.native&&data.editions.length?tag("bake-library","Bake existing recipes in batches","link volume-link","cube"):""}
    <div class="file-buttons">
    ${host?"":tag("save-prefs","Save settings","button")}
    ${tag("launch",host?"Start hosted batch":"Turn on","button hot","play",!data.roomForRecipe||(host&&!p.compatible)?"disabled":"")}
    </div>`);
  if(!data.native||!data.roomForBake)$("bake").disabled=true;
  if(host){
    const limit=()=>{
      const max=$("bake").checked?1:Number($("budget").value);
      const workers=$("workers");
      for(const option of workers.options)option.disabled=Number(option.value)>max;
      workers.value=String(Math.min(Number(workers.value),max));
      workers.disabled=max===1;
    };
    $("budget").onchange=()=>{limit();$("authorize").checked=false};
    $("bake").onchange=limit;
    limit();
  }
  if(!("Notification" in window))$("notify").disabled=true;
}
function commission(mode="codex"){
  makerMode=mode;
  const host=mode==="codex";
  dialog("commission","New brief",`${picker(mode,"commission")}
     ${host?'<label>Creator brief<textarea id="brieftext" maxlength="1600" placeholder="Build a spring-loaded telegraph key with a flag that rises on a hilltop station."></textarea></label>':
     select("family","Workshop plan",families,"auto")}
     <p>${host?"This direction will be sent to a hosted creator only during a budgeted batch. Leave it empty for a new director brief.":"The next workshop session will make a new edition of this design. Choose Hosted creator for an original written brief."}</p>
     ${tag("enqueue","Add to queue","button dark","plus")}`);
}
function revise(mode="workshop"){
  makerMode=mode;
  const r=current();
  const host=mode==="codex";
  const canVary=(data.families.includes(r.family)&&["workshop","rebake"].includes(r.author));
  const palettes=Object.fromEntries(data.palettes.map(([name])=>[name,name]));
  dialog("revise","New edition",`<p>${esc(title(r))} · The original stays in the library.</p>
     ${picker(mode,"revise")}
     ${host?'<label>Direction for the creator<textarea id="change" maxlength="1000" placeholder="Keep the frame and add a lidded cargo basket over the back wheel."></textarea></label>':
      `${select("palette","Enamel palette",{"":"Keep original",...palettes},"")}
      ${select("cue","Sound cue",{"":"Keep original",...Object.fromEntries(data.cues.map(k=>[k,cap(k)]))},"")}
      <label>${r.info.mode==="ride"?"Top speed (m/s)":r.info.mode==="index"?"Steps per second (0.5 to 2)":"Motion rate"}<input id="rate" type="number" inputmode="decimal" step=".05" min="${cart(r)?".6":r.info.mode==="index"?".5":".1"}" max="${cart(r)?"2.4":r.info.mode==="index"?"2":"10"}" placeholder="Keep original"></label>`}
     <p>${host?"Written revisions use an explicitly authorized hosted session. Private review notes stay here.":
       canVary?"Change one setting to adjust this exact recipe. Leave all settings unchanged for a new variant of the same family.":"Choose a setting to change on this exact recipe."}</p>
     ${tag("queue-revision","Queue revision","button dark","plus")}`);
}
async function configure(){
  remember("maker",makerMode);
  if(makerMode==="workshop")remember("slots",$("slots").value);
  native=$("bake").checked;
  remember("native",native?"on":"off");
  audible=false;
  if($("notify").checked&&"Notification" in window){
    if(Notification.permission==="default")await Notification.requestPermission();
    audible=Notification.permission==="granted";
  }
  remember("notifications",audible?"on":"off");
}
async function read(path,settings){
  const res=await fetch(path,{cache:"no-store",...settings});
  const body=await res.json();
  if(!res.ok)throw Error(body.error||"Request failed");
  return body;
}
let version=0;
async function sync(){
  if(offline)return;
  const requestId=++version;
  const fresh=await read("/status");
  if(requestId!==version)return;
  const prior=new Map(rows().map(r=>[r.id,r.status]));
  const recent=new Set(fresh.items.map(r=>r.id));
  const complete=status=>["ready","built","verified","needs_review","failed","interrupted"].includes(status);
  const arrivals=fresh.items.filter(r=>complete(r.status)&&!complete(prior.get(r.id))).sort((a,b)=>a.updated.localeCompare(b.updated));
  extra=rows().filter(r=>!recent.has(r.id));
  if(fetchedAll)fresh.more=false;
  data=fresh;
  if(arrivals.length){
    for(const r of arrivals){
      if(audible&&"Notification" in window&&Notification.permission==="granted"){
        try{
          const n=new Notification("MatterFactory · "+states[r.status],{body:title(r),icon:r.media.drawing,tag:"mf-"+r.id});
          n.onclick=()=>{window.focus();choose(r.id);n.close()};
        }catch{}
      }
    }
    if(!desk.open){
      toast(arrivals.map(r=>`${title(r)} · ${states[r.status]}`).join("  /  "));
      const editing=$("note")&&!$("note").hidden;
      if(follow&&!editing&&section==="home"&&!document.fullscreenElement&&!document.querySelector("video"))choose(arrivals.at(-1).id,true);
    }
  }
  paint();
}
async function action(op,payload={}){
  if(offline)throw Error("Open MatterFactory.command to make changes.");
  if(handling)throw Error("Finishing the previous action.");
  handling=true;
  try{
    const reply=await read("/action",{method:"POST",headers:{"Content-Type":"application/json","X-MatterFactory":CONFIG.token},
       body:JSON.stringify({action:op,...payload})});
    if(desk.open)close();
    if(reply.updated)extra=extra.map(r=>r.id===reply.updated.id?reply.updated:r);
    await sync();
    return reply;
  }finally{handling=false}
}
function advance(r){
  const next=rows().find(v=>v.id!==r.id&&pending(v));
  if(next)choose(next.id);
}
async function launch(host=false){
  if(host&&!$("authorize")?.checked)throw Error("Confirm the subscription limit for this batch first.");
  const length=host?$("budget").value:($("batch")?.value||"continuous");
  const payload={author:host?"codex":"workshop",count:length==="continuous"?1:Number(length),continuous:length==="continuous",native};
  payload.reviewSlots=Number($("slots")?.value||pref("slots","8"));
  if(host){payload.authorize="use-hosted-subscription";payload.policy=data.flow.revision;payload.workers=Number($("workers").value)}
  follow=true;
  await action("start",payload);
}
const note=()=>$("note")?.value||"";
let fetchedAll=!data.more;
let fetching=null;
function fetchOlder(){
  if(offline||!data.more||!rows().length)return Promise.resolve();
  if(!fetching){
    fetching=read("/older/"+rows().at(-1).id).then(next=>{
      extra.push(...next.items);
      data.more=next.more&&next.items.length>0;
      fetchedAll=!data.more;
      $("older").hidden=fetchedAll;
    }).finally(()=>{fetching=null});
  }
  return fetching;
}
async function openLibrary(){
  section="library";paint();window.scrollTo(0,0);
  while(data.more&&section==="library")await fetchOlder();
  paint();
}
async function openBookmark(){
  const hash=location.hash.slice(1);
  if(desk.open){disposeVolume();close()}
  if(hash==="library"||hash.startsWith("library?")){
    const q=new URLSearchParams(hash.slice(8));
    const ids=q.get("ids")||"";
    if(ids&&!/^[1-9]\d{0,8}(?:,[1-9]\d{0,8}){0,63}$/.test(ids)){
      toast("Invalid edition list.");return;
    }
    selection=ids?[...new Set(ids.split(",").map(Number))]:[];
    browsing=[];
    filter=selection.length?"Selection":data.portable&&!data.editions?.length?"Designs":"Latest";
    $("query").value=(q.get("q")||"").slice(0,120);
    const angle=q.get("angle");
    $("angle").value=[...$("angle").options].some(o=>o.value===angle)?angle:"drawing";
    await openLibrary();
    const missing=selection.filter(id=>!item(id));
    if(missing.length)toast("Unavailable in this collection · "+missing.join(", "));
    return;
  }
  const deep=/^(layers|view|ride)-(\d+)(?:\?(.{0,240}))?$/.exec(hash);
  const target=Number(deep?deep[2]:hash);
  if(!Number.isSafeInteger(target)||target<=0)return;
  while(data.more&&rows().at(-1)?.id>target)await fetchOlder();
  if(hash!==location.hash.slice(1))return;
  if(item(target)){
    choose(target);
    if(deep?.[1]==="layers")await inspectLayers(item(target),deep[3]);
    if(deep?.[1]==="view")await explore(item(target),deep[3]);
    if(deep?.[1]==="ride")await ridePreview(item(target));
  }
  else toast("This edition is unavailable in this collection.");
}
$("query").addEventListener("input",paint);
$("angle").addEventListener("change",paint);
async function doAction(b){
  const name=b.dataset.action, r=current(), id=selected, list=rows();
  switch(name){
    case "home":section="home";filter="Latest";if(first())choose(first().id,true);else paint();break;
    case "library":await openLibrary();break;
    case "try":{
      if(!playground)break;
      const target=item(Number(b.dataset.id));
      selected=target.id;
      if(target.info.mode==="ride")await ridePreview(target);
      else await explore(target);
      break;
    }
    case "pick":{
      if(!playground)break;
      const target=item(Number(b.dataset.id)),key=target.info.design_sha256;
      if(picks.has(key))picks.delete(key);
      else picks.add(key);
      galleryKey="";paint();
      document.querySelector(`[data-action="pick"][data-id="${target.id}"]`)?.focus({preventScroll:true});
      break;
    }
    case "save-picks":if(playground)savePicks();break;
    case "parent":{
      const target=r?.parent;
      if(!target)break;
      while(data.more&&rows().at(-1)?.id>target)await fetchOlder();
      if(item(target))choose(target,false,view);
      else toast("The earlier edition is unavailable.");
      break;
    }
    case "select":{
      browsing=section==="library"?[...matches]:[];
      choose(Number(b.dataset.id),false,section==="library"?$("angle").value:"drawing");
      window.scrollTo(0,0);break;
    }
    case "filter":filter=b.dataset.filter;paint();break;
    case "older":{
      await fetchOlder();paint();break;
    }
    case "prev":case "next":{
      const path=route(list);
      const delta=name==="prev"?1:-1;
      const i=path.findIndex(j=>j.id===selected)+delta;
      if(i===path.length&&path===list&&data.more)await fetchOlder();
      const updated=route(rows());
      const target=updated[updated.findIndex(j=>j.id===selected)+delta];
      if(target)choose(target.id,false,path===list?"drawing":$("angle").value);break;
    }
    case "method":method();break;
    case "close":close();break;
    case "settings":settings(pref("maker","workshop"));break;
    case "maker":({settings,commission,revise})[b.dataset.where](b.dataset.mode);break;
    case "commission":commission();break;
    case "enqueue":{
      const result=await action("commission",{author:makerMode,brief:$("brieftext")?.value||"",family:$("family")?.value||"auto"});
      toast(`Queued #${num(result.queued)} for ${makerMode==="codex"?"the next hosted batch":"the workshop"}.`);
      break;
    }
    case "cancel":await action("cancel",{id});toast("Request cancelled.");break;
    case "revise":revise();break;
    case "queue-revision":{
      const tuning={};
      for(const field of ["palette","cue","rate"])if($(field)?.value)tuning[field]=field==="rate"?Number($(field).value):$(field).value;
      const result=await action("review",{id,author:makerMode,decision:"revise",change:$("change")?.value||"",tuning,note:note()});
      toast(`Edition #${num(result.queued)} queued. The original is saved.`);break;
    }
    case "keep":case "pass":case "clear":
      await action("review",{id,decision:name,note:note()});
      toast((name==="clear"?"Decision cleared":decisionLabels[name])+" · "+title(r));
      if(name!=="clear")advance(r);break;
    case "review-next":{const n=list.find(pending);if(n)choose(n.id);else{filter="To review";await openLibrary()}break}
    case "active":choose(data.state.job,true);break;
    case "note":$("note").hidden=!$("note").hidden;if(!$("note").hidden)$("note").focus();break;
    case "details":await details(r);break;
    case "files":files(r);break;
    case "volume":await explore(r);break;
    case "track":await ridePreview(r);break;
    case "layers":await inspectLayers(r);break;
    case "tab":case "film":
      view=name==="film"?"movie":b.dataset.tab;back=false;drawScene(r,true);break;
    case "sound":
      if(!audio.paused){audio.pause();audio.currentTime=0;break}
      audio.src=r.media.sound;audio.volume=.58;await audio.play();break;
    case "reverse":back=!back;drawScene(r);break;
    case "expand":
      if(document.fullscreenElement)await document.exitFullscreen();
      else await $("scene").requestFullscreen();
      break;
    case "save-prefs":await configure();close();paint();toast("Workshop settings saved.");break;
    case "launch":
      if(makerMode==="codex"&&!$("authorize").checked)throw Error("Confirm the session limit to start a hosted batch.");
      await configure();await launch(makerMode==="codex");break;
    case "power":
      if(data.state.running)await action("stop");
      else if(data.queue.codex&&!data.queue.workshop)settings("codex");
      else if(pref("maker","")==="workshop"&&data.roomForRecipe&&(!native||data.roomForBake))await launch(false);
      else settings(data.queue.workshop?"workshop":pref("maker",data.flow.compatible?"codex":"workshop"));
      break;
    case "bake-library":bakeLibrary();break;
    case "start-bakes":{
      await action("bake-library",{limit:Number($("bakeLimit").value),keptOnly:$("keptOnly").checked,players:$("players").checked});
      follow=true;toast("Baking selected recipes one at a time.");break;
    }
    case "bake":await action("bake",{id});follow=true;toast("Baking a new, linked edition.");break;
    case "prefab":await action("prefab",{id});follow=true;toast("Checking a new prefab on the server. No player will open.");break;
    case "play":audio.pause();await action("play",{id});toast("Opening a fresh Virtual Matter player. Startup can take a minute.",6500);break;
  }
}
document.addEventListener("click",event=>{
  const b=event.target.closest("[data-action]");
  if(b&&!b.disabled)doAction(b).catch(e=>toast(e.message,7000));
  else if(event.target===desk){
    const rect=desk.getBoundingClientRect();
    if(event.clientX<rect.left||event.clientX>rect.right||event.clientY<rect.top||event.clientY>rect.bottom)close();
  }
});
audio.onplay=()=> $("listen")?.classList.add("on");
audio.onpause=()=> $("listen")?.classList.remove("on");
desk.onclose=()=>{
  if(desk.open)return;
  modal="";disposeVolume();
  if(/^#(ride|view|layers)-\d+(\?|$)/.test(location.hash))
    try{history.replaceState(null,"",section==="library"?"#library":"#"+selected)}catch{}
};
document.addEventListener("keydown",event=>{
  if(desk.open||section!=="home"||event.metaKey||event.ctrlKey||event.altKey||event.target.closest("input,textarea,select,video"))return;
  if(["ArrowRight","ArrowLeft"].includes(event.key)){
    event.preventDefault();$(event.key==="ArrowLeft"?"prev":"next").click()
  }
});
async function poll(){
  try{await sync()}catch{if(!desk.open)toast("Review room disconnected. Reopen MatterFactory.command to reconnect.")}
  finally{setTimeout(poll,data.state.running?2100:6900)}
}
paint();
const showBookmark=()=>openBookmark().catch(e=>toast(e.message));
window.addEventListener("hashchange",showBookmark);
if(location.hash&&!item(anchor))showBookmark();
if(!offline)setTimeout(poll,1300);
