'use strict';
for(const history of document.querySelectorAll('[data-history]')){
 const stages=Array.from(history.querySelectorAll('[data-stage]'));
 const sequence=history.querySelector('[data-sequence]');
 let active=0,mode='overview',mask=false;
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
    sequence.setAttribute('aria-valuetext','Request '+n+' of '+stages.length+'. '+page.dataset.step);
    current.textContent=page.dataset.step;
    history.querySelector('[data-count]').textContent='Request '+n+' / '+stages.length;
    steps.forEach(b=>b.disabled=Number(b.dataset.move)<0?n===1:n===stages.length);
    ticks.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.tick)===n)));
   }
   for(const cell of document.querySelectorAll('[data-jump]')){
     if(Number(cell.dataset.jump)===n)cell.setAttribute('data-active','');
     else cell.removeAttribute('data-active');
   }
   const b=page.querySelector('[data-view="'+mode+'"]');
   if(b && b.getAttribute('aria-pressed')!=='true')b.click();
   if(save)window.history.replaceState(null,'','#stage-'+n);
   if(anchor){history.scrollIntoView({block:'start'});if(sequence)sequence.focus({preventScroll:true})}
 };
 if(sequence){
   sequence.addEventListener('input',()=>set(sequence.value,false));
   ticks.forEach(b=>b.addEventListener('click',()=>set(b.dataset.tick,false)));
   steps.forEach(b=>b.addEventListener('click',()=>set(active+Number(b.dataset.move),false)));
 }
 history.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>{mode=b.dataset.view}));
 document.querySelectorAll('[data-jump]').forEach(k=>k.addEventListener('click',event=>{event.preventDefault();set(k.dataset.jump,true)}));
 const read=()=>{const found=location.hash.match(/^#stage-(\d+)$/);set(found?.[1]||history.dataset.start||1,!!found,false)};
 addEventListener('hashchange',()=>{if(location.hash.startsWith('#stage-'))read()});
 read();
}
