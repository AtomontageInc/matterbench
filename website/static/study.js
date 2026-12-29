'use strict';

function captureLayout(path){
  const phone=path.match(/\/(portrait|landscape)-[^/]+\.jpg$/)?.[1];
  if(phone)return phone;
  // Both towns used a portrait phone for player one and a landscape phone for player two.
  const guest=path.match(/\/e0[45]\/(?:0[7-9]|10)\/vm\/(?:hunt|trains)(?:-[a-z])?\/[^/]+-([12])\.jpg$/)?.[1];
  const local=path.match(/\/e0[45]\/(?:0[7-9]|10)\/three\/(?:hunt(?:-[a-z])?|wave)\/player-([12])\/[^/]+\.jpg$/)?.[1];
  return ({1:'portrait',2:'landscape'})[guest||local];
}
function oldLinks(){
  // Retain links to a particular request, guide entry or progress panel on renamed pages.
  const [moved] = document.querySelectorAll('a[data-benchmark-redirect]');
  if (moved) {
    location.replace(moved.pathname + location.search + location.hash);
    return;
  }
  if(location.pathname==='/' && /^#(?:look|axes|family|walk|descent|floor|tasks|farm|field|validation|explore|findings|controls|task|experiment|history|method|reproduce|home)(?:$|[/:?])/.test(location.hash)){
    location.replace('/archive.html'+location.hash);
  }
}
oldLinks();
addEventListener('hashchange',oldLinks);
for(const box of document.querySelectorAll('[data-gallery]')){
  const shots=[...box.querySelectorAll('figure')],buttons=[...box.querySelectorAll('[data-view]')],tray=box.querySelector('.pair');
  const pick=b=>{
    const v=b.dataset.view;
    for(const choice of buttons)choice.setAttribute('aria-pressed',String(choice===b));
    for(const fig of shots){
      const a=fig.querySelector('.full'),img=a.querySelector('img');
      const path=fig.dataset.dir+'/'+(fig.getAttribute('data-path-'+v)||v+'.jpg');
      const orientation=captureLayout(path);
      if(orientation)a.dataset.layout=orientation;
      else delete a.dataset.layout;
      if(a.getAttribute('href')!==path){a.href=path;img.src=path}
      img.alt=fig.dataset[v]||b.textContent+' in this world';
      a.setAttribute('aria-label','Open full image. '+img.alt);
    }
    const note=box.querySelector('[data-caption]');
    note.textContent=b.dataset.note||'';
  };
  buttons.forEach(b=>b.onclick=()=>pick(b));
  const mask=box.querySelector('[data-mask]');
  if(!mask)continue;
  const maskChange=hide=>{
    if(hide){
      buttons[0].click();
      const n=crypto.getRandomValues(new Uint8Array(1))[0]%2;
      tray.append(shots[n],shots[1-n]);
    }
    if(!hide)tray.append(...shots);
    [...tray.children].forEach((f,i)=>{
      f.querySelector('[data-identity]').hidden=hide;
      f.querySelector('[data-name]').hidden=!hide;
      const label='World '+(i===0?'A':'B');
      f.querySelector('[data-name]').textContent=label;
      const link=f.querySelector('.full'),img=link.querySelector('img');
      if(hide){
        img.dataset.fullAlt=img.alt;
        img.alt=label+', overview';
      }else if(img.dataset.fullAlt){
        img.alt=img.dataset.fullAlt;
        delete img.dataset.fullAlt;
      }
      link.setAttribute('aria-label','Open full image. '+img.alt);
    });
    mask.setAttribute('aria-pressed',String(hide));
    mask.textContent=hide?'Reveal environments':'Hide labels and shuffle the views';
    box.querySelector('[data-switch]').hidden=hide;
    box.querySelector('[data-caption]').textContent=hide?'Choose a view you prefer before revealing the labels. Visual style can give clues to the environment. No preference data are sent or stored.':buttons.find(b=>b.getAttribute('aria-pressed')==='true').dataset.note;
    if(hide)tray.scrollIntoView({block:'nearest'});
  };
  mask.onclick=()=>maskChange(mask.getAttribute('aria-pressed')!=='true');
}
document.documentElement.classList.add('ready');
