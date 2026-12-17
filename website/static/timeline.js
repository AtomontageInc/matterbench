'use strict';
for(const history of document.querySelectorAll('[data-history]')){
 const stages=Array.from(history.querySelectorAll('[data-stage]'));
 const sequence=history.querySelector('[data-sequence]');
 const planned=Number(history.dataset.planned)||stages.length;
 let active=0,mode='overview',selecting=false;
 const saveView=(n,view)=>{
   const suffix=view && view!=='overview'?'-'+view:'';
   window.history.replaceState(null,'','#stage-'+n+suffix);
 };
 const steps=history.querySelectorAll('[data-move]');
 const ticks=history.querySelectorAll('[data-tick]');
 const current=history.querySelector('output');
 const set=(input,anchor,save=true)=>{
   const n=Math.min(stages.length,Math.max(1,Number(input)||1));
   active=n;
   const page=stages[n-1];
   stages.forEach(k=>{k.hidden=k!==page;k.classList.toggle('active-stage',k===page)});
   if(sequence){
    sequence.value=String(n);
    sequence.setAttribute('aria-valuetext','Request '+n+' of '+planned+'. '+stages.length+' published. '+page.dataset.step);
    current.textContent=page.dataset.step;
    history.querySelector('[data-count]').textContent='Request '+n+' / '+planned;
    steps.forEach(b=>b.disabled=Number(b.dataset.move)<0?n===1:n===stages.length);
    ticks.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.tick)===n)));
   }
   for(const cell of document.querySelectorAll('[data-jump]')){
     if(Number(cell.dataset.jump)===n)cell.setAttribute('data-active','');
     else cell.removeAttribute('data-active');
   }
   const masked=page.querySelector('[data-mask][aria-pressed="true"]');
   const b=!masked && (page.querySelector('[data-view="'+mode+'"]') || page.querySelector('[data-view="overview"]'));
   if(b && b.getAttribute('aria-pressed')!=='true'){
     selecting=true;
     try{b.click()}finally{selecting=false}
   }
   if(save)saveView(n,b && b.dataset.view);
   if(anchor){history.scrollIntoView({block:'start'});if(sequence)sequence.focus({preventScroll:true})}
 };
 if(sequence){
   sequence.addEventListener('input',()=>set(sequence.value,false));
   ticks.forEach(b=>b.addEventListener('click',()=>set(b.dataset.tick,false)));
   steps.forEach(b=>b.addEventListener('click',()=>set(active+Number(b.dataset.move),false)));
 }
 history.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>{
   if(selecting || !stages[active-1]?.contains(b))return;
   mode=b.dataset.view;
   saveView(active,mode);
 }));
 document.querySelectorAll('[data-jump]').forEach(k=>k.addEventListener('click',event=>{event.preventDefault();set(k.dataset.jump,true)}));
 const read=()=>{
   const found=location.hash.match(/^#stage-(\d+)(?:-([a-z]+))?$/);
   mode=found?.[2]||'overview';
   set(found?.[1]||history.dataset.start||1,!!found,false);
 };
 addEventListener('hashchange',()=>{if(location.hash.startsWith('#stage-'))read()});
 read();
}
