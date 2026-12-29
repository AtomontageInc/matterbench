'use strict';
// A fresh local ballot. No account, storage or submission endpoint.
(async () => {
  const box = document.querySelector('[data-preference]');
  if (!box) return;
  const get = selector => box.querySelector(selector);
  const state = get('[data-status]');
  const choices = get('[data-choices]');
  const submit = get('[data-commit]');
  const buttons = [...choices.querySelectorAll('button')];
  const frames = [...box.querySelectorAll('img')];
  const arms = ['vm','three'];
  const randomBit = () => crypto.getRandomValues(new Uint8Array(1))[0] % 2;
  const hex = bytes => Array.from(new Uint8Array(bytes), x => x.toString(16).padStart(2,'0')).join('');
  const toData = bytes => new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(new Blob([bytes], {type:'image/jpeg'}));
  });
  const sha = async bytes => hex(await crypto.subtle.digest('SHA-256',bytes));
  const refresh = () => {
    const ready = buttons.every(b=>b.disabled);
    submit.disabled = !ready || !get('select').value;
  };
  try {
    const info = JSON.parse(box.dataset.preference);
    if (randomBit()) arms.reverse();
    const records = arms.map(arm => {
      const order = randomBit() ? [9,10] : [10,9];
      return {arm, order, photos:order.map(n=>info.frames[arm][n-9]), choice:null};
    });
    let cursor = 0;
    const ballot = {version:info.version,registration:info.registration,slot:info.slot,
      id:hex(crypto.getRandomValues(new Uint8Array(16))),declaration:null,observations:records};
    // Load in canonical order so the request sequence does not encode display positions.
    const all = new Map();
    for (const arm of ['vm','three']) {
      for (const turn of [9,10]) {
        for (const view of ['arrival','overview']) {
          const key = info.frames[arm][turn-9][view];
          const response = await fetch('/phase2/results/'+info.slot+'/'+(turn===9?'09':'10')+'/'+arm+'/'+view+'.jpg',
              {credentials:'omit',redirect:'error'});
          if (!response.ok) throw new Error();
          const bytes = await response.arrayBuffer();
          if (await sha(bytes) !== key) throw new Error();
          all.set(key,await toData(bytes));
        }
      }
    }
    const display = async () => {
      const pair = records[cursor];
      get('[data-photos]').hidden=true;
      choices.hidden=true;
      await Promise.all(frames.map(async img => {
        img.src = all.get(pair.photos[Number(img.dataset.side)][img.dataset.camera]);
        await img.decode();
      }));
      state.textContent = 'Town ' + (cursor+1) + ' of ' + records.length;
      get('[data-photos]').hidden=false;
      choices.hidden=false;
      buttons.forEach(b=>b.disabled=false);
      if (cursor>0) state.focus();
    };
    for (const b of buttons) b.addEventListener('click',async () => {
      buttons.forEach(other=>other.disabled=true);
      records[cursor].choice=b.value;
      cursor++;
      if (cursor < records.length) {
        try { await display(); } catch { state.textContent='Could not display both views. Reload before voting.'; }
        return;
      }
      get('[data-photos]').hidden=true;
      choices.hidden=true;
      state.textContent='Both comparisons complete';
      get('[data-reviewer]').hidden=false;
      get('select').addEventListener('change',refresh);
      state.focus();
      refresh();
    });
    submit.addEventListener('click',() => {
      if (submit.disabled || !get('select').value || records.some(r=>!r.choice)) return;
      ballot.declaration=get('select').value;
      const save=get('[data-save]');
      const file=new Blob([JSON.stringify(ballot,null,2)+'\n'],{type:'application/json'});
      save.href=URL.createObjectURL(file);
      save.download='matterbench-'+ballot.slot+'-'+ballot.id.slice(0,8)+'.json';
      for (const row of records) {
        const line=document.createElement('li');
        const label=row.arm==='vm'?'Virtual Matter':'Three.js';
        const pick={A:'A',B:'B',tie:'No preference',uncertain:'Cannot judge'}[row.choice];
        line.textContent=label+' · A was request '+row.order[0]+', B was request '+row.order[1]+'. Your choice was '+pick+'.';
        get('[data-key]').append(line);
      }
      get('[data-reviewer]').hidden=true;
      get('[data-finished]').hidden=false;
      state.textContent='Your choices';
      state.focus();
    });
    await display();
  } catch {
    state.textContent='This comparison needs eight verified photographs. Reload to try again.';
  }
})();
