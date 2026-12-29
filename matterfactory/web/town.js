"use strict";

(() => {
  const $ = id => document.getElementById(id);
  const bytes = new TextEncoder();
  const raw = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const names = CATALOG.order;
  const fort = k => k.startsWith("fort-");
  const total = names.reduce((n, k) => n + CATALOG.styles[k].n, 0);
  const original = "original";
  const labels = {width:"Width", depth:"Depth", towers:"Towers", floors:"Floors", rooms:"Rooms"};
  let key, sheet, active, paint = original, view, request = 0, pending, sound, cancel;
  const clean = s => s.replace(/^Install at \d+(\.\d+)?x\. /, "").replace(/^\d+ x \d+ m, \d+ floors?, \d+ rooms\. /, "");
  const unique = values => [...new Set(values)].sort((a, b) => a - b);
  const lookup = (style, k) => CATALOG.styles[style].defaults[k];

  // A range of lightness values can be derived from one accent. Store the
  // Python colour lookup tables, including its rounding at half steps.
  function fill(row, finish) {
    if (finish !== original && !/^[0-9a-f]{6}$/.test(finish)) throw Error("Choose six hex digits.");
    const colors = row.swatches.map(([base, lookup]) => {
      if (finish === original) return base;
      const ramp = raw(lookup);
      return finish.match(/../g).map(s => ramp[parseInt(s, 16)].toString(16).padStart(2, "0")).join("");
    });
    const text = s => s.replace(/@(\d+)@/g, (_, i) => colors[+i]);
    return {text:text(row.recipe), lua:text(row.lua)};
  }

  // The files are already small. A stored ZIP keeps the kit readable by
  // standard archive tools and requires no third-party code or network.
  function zip(files) {
    const parts = [], directory = [];
    let offset = 0, size = 0;
    for (const [filename, value] of Object.entries(files)) {
      const name = bytes.encode(filename);
      const data = typeof value === "string" ? bytes.encode(value) : value;
      let crc = -1;
      for (const n of data) {
        crc ^= n;
        for (let i=0; i<8; i++) crc = (crc>>>1) ^ ((crc&1) ? 0xedb88320 : 0);
      }
      const head = new DataView(new ArrayBuffer(30));
      head.setUint32(0, 0x04034b50, true);
      head.setUint16(4, 20, true);
      head.setUint16(6, 2048, true);
      head.setUint16(12, 33, true);
      head.setUint32(14, ~crc, true);
      for (const i of [18, 22]) head.setUint32(i, data.length, true);
      head.setUint16(26, name.length, true);
      const entry = new DataView(new ArrayBuffer(46));
      entry.setUint32(0, 0x02014b50, true);
      entry.setUint16(4, 20, true);
      new Uint8Array(entry.buffer, 6, 26).set(new Uint8Array(head.buffer, 4));
      entry.setUint32(42, offset, true);
      directory.push(entry, name);
      parts.push(head, name, data);
      offset += 30+name.length+data.length;
      size += 46+name.length;
    }
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true);
    for (const i of [8, 10]) end.setUint16(i, directory.length/2, true);
    end.setUint32(12, size, true);
    end.setUint32(16, offset, true);
    return new Blob([...parts, ...directory, end], {type:"application/zip"});
  }

  async function kit(row, data, source) {
    const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes.encode(data.text+row.suffix)));
    const uid = "MF"+Array.from(digest.slice(0,6), b => b.toString(16).padStart(2,"0")).join("");
    const prefix = "Montage/MatterFactory/"+uid+"/";
    const script = s => s.replaceAll("@@KEY@@",uid);
    const files = {"design.json":data.text+"\n"};
    files[prefix+"MF Recipe.lua"] = script(data.lua);
    for (const [name,text] of Object.entries(source.shared)) {
      files[name === "Install.lua" ? name : prefix+name] = script(text);
    }
    for (const [name,ogg] of Object.entries(source.audio)) files[prefix+name] = raw(ogg);
    files["Use.md"] = [
      "# "+JSON.parse(data.text).name+" · "+uid,
      "This is an editable Virtual Matter source kit. It contains the selected design and compiled Lua with shared building sound effects. A Studio bake is still required.",
      "## Build and place",
      "1. Use a fresh, empty iteration 80 test project at 128 voxels per metre with Touch Kit. The test player takes over input and replaces the normal camera.",
      "2. Import the Montage folder. After scripts and audio are indexed, run Install.lua once on the server. Wait for the root MF Build status to reach ready. Save the build once, reload and verify its parts in a fresh guest.",
      "3. The demonstration shows a reduced model. When placing the reusable prefab, set the root uniform scale to "+row.scale+" once. Keep the children in root space. Supply interactions in that same frame.",
      "4. Use the on-screen stick and drag to turn. On desktop use WASD and the mouse. Use E or Open for the entrance and J or Bell for the sound. Check both phone orientations.",
      "To generate a complete MatterFactory edition including fresh drawings and checks, import design.json into a private workbench. Preserve this source as a separate version."
    ].join("\n\n")+"\n";
    return zip(files);
  }

  function download(name, blob) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  }
  async function save(lua) {
    if (!active) return;
    const row = active, data = fill(row, paint);
    const name = [key,...Object.values(row.params), paint].join("-");
    try {
      if (lua) {
        $("kit").disabled = true;
        download(name+".zip", await kit(row, data, sheet));
      } else {
        download(name+".json", new Blob([data.text+"\n"], {type:"application/json"}));
      }
      $("notice").textContent = lua ? "Lua, JSON, sound effects and installation notes." : "Import design.json into MatterFactory.";
    } catch (e) {
      $("notice").textContent = "Could not save this kit. "+e.message;
    } finally { $("kit").disabled = !active; }
  }

  function play(slot) {
    if (sound) sound.pause();
    const src = sheet.audio["MF "+slot+".ogg"];
    if (!src) return;
    sound = new Audio("data:audio/ogg;base64,"+src);
    sound.volume = .35;
    sound.play().catch(() => { $("notice").textContent = "OGG playback unavailable. The sound is included in the Lua kit."; });
  }
  function button(label, value, fn) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.dataset.value = String(value);
    b.addEventListener("click", fn);
    return b;
  }
  function pressed(root, value) {
    for (const b of root.querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.value === String(value)));
  }
  function options() {
    const parent = $("dimensions");
    const focus = document.activeElement.closest("#dimensions [data-field]");
    parent.replaceChildren();
    for (const field of Object.keys(labels)) {
      if (!Object.hasOwn(active.params,field)) continue;
      const value=active.params[field];
      const valid = sheet.variants.filter(({params:p}) => field !== "rooms" ||
        p.floors===active.params.floors && p.width===active.params.width && p.depth===active.params.depth);
      const choices = unique(valid.map(v => v.params[field]));
      const segmented = field==="towers" || field==="rooms";
      const block = document.createElement(segmented ? "section" : "label");
      block.dataset.field = field;
      if (segmented) {
        const label = document.createElement("h2");
        label.textContent = labels[field];
        const list = document.createElement("div");
        list.className = "segments";
        list.setAttribute("role","group");
        list.setAttribute("aria-label",labels[field]);
        for (const n of choices) list.append(button(String(n), n, () => resize(field,n)));
        pressed(list, value);
        const row = document.createElement("div");
        row.className = "labelrow";
        row.append(label);
        block.append(row,list);
      } else {
        const select = document.createElement("select");
        select.id = "dim_"+field;
        for (const n of choices) select.add(new Option(String(n)+(["width","depth"].includes(field)?" m":""),String(n)));
        select.value = String(value);
        select.disabled = choices.length===1;
        select.addEventListener("change", () => resize(field,+select.value));
        block.append(document.createTextNode(labels[field]), select);
      }
      parent.append(block);
      if (focus?.dataset.field === field) block.querySelector("select,button[aria-pressed=true]")?.focus({preventScroll:true});
    }
  }
  function resize(field, n) {
    if (active.params[field]===n) return;
    const desired = {...active.params,[field]:n};
    if (field==="floors") desired.rooms = Math.round(active.params.rooms*n/active.params.floors);
    active = choose(sheet.variants, desired);
    options();
    draw();
  }
  function choose(rows, values) {
    let best, error = Infinity;
    for (const row of rows) {
      const delta = Object.entries(row.params).reduce((a,[k,n]) =>
        a+Math.abs(n-values[k])*(k==="rooms"?1:20),0);
      if (delta < error) { error=delta; best=row; }
    }
    return best || rows[0];
  }
  function finish(c) {
    paint = c;
    const hex = paint===original ? lookup(key,"color") : paint;
    $("custom").value = "#"+hex;
    $("hex").textContent = paint===original ? "Original" : "#"+hex;
    pressed($("colors"), paint);
    $("customLabel").classList.toggle("active",paint!==original&&!$("colors").querySelector('[aria-pressed="true"]'));
  }
  function address() {
    const params = new URLSearchParams(active.params);
    if (paint !== original) params.set("color",paint);
    const hash = "#"+key+"?"+params;
    if (hash!==location.hash) {
      try {history.replaceState(null,"",hash)} catch { /* Local file history can be restricted. */ }
    }
  }
  function draw() {
    clearTimeout(pending);
    if (!active) return;
    const d = JSON.parse(fill(active,paint).text);
    const p = active.params;
    address();
    $("description").textContent = clean(d.story);
    $("metrics").textContent = p.width+" × "+p.depth+" m · "+(p.towers!==undefined ?
      p.towers+" tower"+(p.towers===1?"":"s") :
      p.floors+" floor"+(p.floors===1?"":"s")+" · "+p.rooms+" rooms");
    $("scale").textContent = d.parts.reduce((n,x) => n+x.brushes.length,0)+" voxel operations · "+active.scale+"× placement";
    $("action").disabled = $("cue").disabled = true;
    $("kit").disabled = $("json").disabled = false;
    $("status").textContent = "Updating…";
    if (cancel) cancel();
    const stamp = ++request;
    cancel = () => {};
    const canvas = document.createElement("canvas");
    canvas.tabIndex = 0;
    canvas.setAttribute("aria-label",d.name+". Drag or use arrow keys to rotate. Pinch or scroll to zoom.");
    $("view").replaceChildren(canvas);
    view = canvas;
    $("part").replaceChildren(new Option("All parts",""));
    $("material").replaceChildren(new Option("All materials","0"));
    $("axis").value = "z";
    $("depth").value = 1000;
    $("pose").textContent = "Drag to turn";
    let ready=false;
    const ui={};
    for (const id of ["part","material","mm","axis","count","depth","action","cue","in","out","reset"]) ui[id]=$(id);
    // The shared viewer reports distance in reduced model space.
    const scale=active.scale;
    ui.mm={set textContent(text) {
      $("mm").textContent=text.endsWith(" mm") ? (parseInt(text,10)*scale/1000).toFixed(2)+" m" : text;
    }};
    ui.engage=() => {if(ready) play("click")};
    ui.hear=() => play("cue");
    ui.speed=(amount,on) => {
      if (!ready) return;
      $("pose").textContent = amount>.999 ? "Entrance open" : amount<.001 ? "Drag to turn" : on?"Opening…":"Closing…";
    };
    requestAnimationFrame(() => {
      if (stamp!==request || canvas!==view) return;
      try {
        cancel = Volume.mount(canvas,d,ui);
        ready=true;
        $("action").disabled = $("cue").disabled = false;
        $("status").textContent = "";
        document.body.dataset.ready=key;
      } catch (e) {
        $("status").textContent = e.message+" The downloads are still available.";
      }
    });
  }
  function styleButtons() {
    const box = $("styles");
    box.replaceChildren();
    for (const k of names) if (fort(k)===fort(key)){
      const item = button(CATALOG.styles[k].label,k,() => select(k));
      item.title = CATALOG.styles[k].name;
      box.append(item);
    }
    pressed(box,key);
    for (const b of $("kinds").children) b.setAttribute("aria-pressed",String((b.dataset.group==="fort")===fort(key)));
  }
  async function select(k,params={},color=original) {
    clearTimeout(pending);
    key=k;
    const stamp=++request;
    const style=CATALOG.styles[k];
    active=null;
    document.body.dataset.ready="";
    if (cancel) {cancel();cancel=null;}
    if (sound) sound.pause();
    $("kit").disabled=$("json").disabled=$("action").disabled=$("cue").disabled=true;
    $("title").textContent=style.name;
    document.title=style.name+" · Town Works";
    $("type").textContent="Town Works  /  "+(fort(k)?"Fort":"Town building");
    $("status").textContent="Preparing "+style.label.toLowerCase()+" layouts…";
    $("notice").textContent=total+" layouts · Offline recipe preview";
    $("dimensions").replaceChildren();
    styleButtons();
    try {
      const stream=new Blob([raw(style.pack)]).stream().pipeThrough(new DecompressionStream("gzip"));
      const book=await new Response(stream).json();
      if (stamp!==request) return;
      sheet=book;
      active=choose(sheet.variants,{...style.defaults,...params});
      finish(color);
      options();
      draw();
    } catch (e) { $("status").textContent="Open this file in a current browser with WebGL 2 and gzip support. "+e.message; }
  }
  function start() {
    const [name,query]=location.hash.slice(1).split("?");
    const params = new URLSearchParams(query);
    const sizes={};
    for (const [k,v] of params) if (Object.hasOwn(labels,k)&&/^\d{1,2}$/.test(v)) sizes[k]=+v;
    select(names.includes(name)?name:names[0],sizes,/^[0-9a-f]{6}$/.test(params.get("color"))?params.get("color"):original);
  }
  for(const name of ["red","blue","green","gold","pink"]) {
    const hex=CATALOG.tints[name];
    const b=button("",hex,() => {finish(hex);draw()});
    b.title=name[0].toUpperCase()+name.slice(1);
    b.setAttribute("aria-label",b.title);
    b.style.setProperty("--swatch","#"+hex);
    $("colors").insertBefore(b,$("customLabel"));
  }
  $("original").dataset.value=original;
  $("original").addEventListener("click",()=>{finish(original);draw()});
  $("custom").addEventListener("input",e=>{
    finish(e.target.value.slice(1));
    clearTimeout(pending);
    pending=setTimeout(draw,220);
  });
  for(const b of $("kinds").children) b.addEventListener("click",()=>{
    if ((b.dataset.group==="fort")!==fort(key)) select(names.find(k=>fort(k)!==fort(key)));
  });
  $("restore").addEventListener("click",()=>select(key));
  $("kit").addEventListener("click",()=>save(true));
  $("json").addEventListener("click",()=>save(false));
  addEventListener("keydown",e=>{
    if (e.altKey||e.ctrlKey||e.metaKey||e.repeat||e.target.closest("select,input,textarea"))return;
    const id={e:"action",j:"cue",r:"reset"}[e.key.toLowerCase()];
    if (id) $(id).click();
  });
  addEventListener("hashchange",start);
  start();
})();
