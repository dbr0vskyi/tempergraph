{
// One run, as [edge travelled, node reached, seconds of work, state it leaves, record frame it writes].
const RUN=[['e0','outline',1.1,'pass'],['e1','check1',.6,'pass',0],['e2','draft',1.7,'pass',1],['e3','check2',.6,'pass'],['e4','judge1',1.3,'back',2],
['loop','draft',1.7,'pass',3],['e3','check2',.6,'pass'],['e4','judge1',1.1,'pass',4],['e5','branch',.8,'pass',5],['e6','review',1.6,'pass'],['e7','judge2',1,'pass'],['e8','you',2.8,'wait',6],['e9','done',.6,'pass',7]];
const LONG={loop:1.3},HOLD=5;let t0=.6;
const EV=RUN.map(r=>{const a=t0,b=a+(LONG[r[0]]||.5),c=b+r[2];t0=c;return{e:r[0],n:r[1],st:r[3],f:r[4],a,b,c}});
const END=t0,still=matchMedia('(prefers-reduced-motion: reduce)');
function state(t){const n={start:'pass'},e={},f=[];let now=null,go=null;
 for(const v of EV){if(t<v.a)break;
  if(v.e==='loop'){delete n.check2;delete e.e3;delete e.e4}
  const p=Math.min(1,(t-v.a)/(v.b-v.a));e[v.e]=[p,v.e==='loop'?'back':'pass'];
  if(p<1){go=[v.e,p];now=null;if(v.e==='loop')now='judge1';continue}
  const busy=t<v.c;n[v.n]=busy?(v.st==='wait'?'wait':v.st==='back'&&t>v.b+.7?'back':'work'):v.st;
  now=v.n;if(v.f!=null&&t>=v.b+(v.c-v.b)*.55)f.push(v.f)}
 return{n,e,f,now:t>=END?null:now,go}}
document.querySelectorAll('[data-flow]').forEach(root=>{
 const gs=[...root.querySelectorAll('[data-graph]')].map(g=>({g,parts:[...g.querySelectorAll('[data-n]')],edges:[...g.querySelectorAll('[data-e]')].map(el=>({el,id:el.dataset.e,run:el.querySelector('.l-run'),base:el.querySelector('.l-base')})),tok:g.querySelector('.l-token')}));
 const why=[...root.querySelectorAll('[data-why]')].map(el=>[el,el.dataset.why.split(' ')]),btn=root.querySelector('.l-pause'),fr=[...root.querySelectorAll('[data-f]')];
 let t=0,last=0,playing=!still.matches,seen=false,raf=0;
 const name=btn.getAttribute('aria-label').replace(/^Pause/,'');
 function draw(){const s=state(t);
  for(const G of gs){
   for(const el of G.parts){const id=el.dataset.n,st=id==='goback'?null:s.n[id];
    st?el.setAttribute('data-st',st):el.removeAttribute('data-st');el.toggleAttribute('data-now',s.now===id)}
   for(const E of G.edges){const v=s.e[E.id];E.run.style.visibility=v?'visible':'hidden';
    if(v){E.run.style.strokeDashoffset=1-v[0];E.el.setAttribute('data-st',v[1])}else E.el.removeAttribute('data-st');E.el.classList.toggle('l-on',!!v&&v[0]===1)}
   if(G.tok){G.tok.setAttribute('visibility',s.go?'visible':'hidden');
    if(s.go&&G.g.getBoundingClientRect().width){const E=G.edges.find(x=>x.id===s.go[0]),q=E.base.getPointAtLength(E.base.getTotalLength()*s.go[1]);G.tok.setAttribute('transform',`translate(${q.x} ${q.y})`)}}}
  for(const [el,ids] of why){const at=ids.includes(s.now)?s.now:ids.filter(i=>s.n[i]).pop(),st=at&&s.n[at];st?el.setAttribute('data-st',st):el.removeAttribute('data-st');el.toggleAttribute('data-now',ids.includes(s.now))}
  fr.forEach((b,i)=>{i===s.f[s.f.length-1]&&t<END?b.setAttribute('aria-current','step'):b.removeAttribute('aria-current')})}
 function tick(now){raf=0;t+=Math.min(.1,(now-(last||now))/1000);last=now;if(t>END+HOLD)t=0;draw();wake()}
 function wake(){if(playing&&seen&&!raf)raf=requestAnimationFrame(tick);if(!(playing&&seen))last=0}
 function set(p){playing=p;last=0;btn.textContent=p?'Pause':'Play';btn.setAttribute('aria-label',(p?'Pause':'Play')+name);wake()}
 btn.onclick=()=>set(!playing);
 fr.forEach((b,i)=>b.onclick=()=>{const v=EV.find(v=>v.f===i);t=v.c-.01;set(false);draw()});
 root.addEventListener('pointerover',e=>{const p=e.target.closest('[data-n]');const id=p&&p.dataset.n;for(const G of gs)for(const el of G.parts)el.classList.toggle('l-hot',!!id&&el.dataset.n===id)});
 root.addEventListener('pointerleave',()=>root.querySelectorAll('.l-hot').forEach(x=>x.classList.remove('l-hot')));
 new IntersectionObserver(x=>{seen=x[0].isIntersecting;wake()},{threshold:.05}).observe(root);
 const calm=()=>{if(still.matches){t=END;set(false)}btn.hidden=still.matches;draw()};
 still.addEventListener('change',calm);calm();
 root.seek=x=>{t=x;set(false);draw()};
});
// The real run of 30 November on its own clock: 672 seconds, played sixty times faster.
document.querySelectorAll('[data-clock]').forEach(root=>{
 const LEN=672,HOLD=5,btn=root.querySelector('.l-pause'),outs=[...root.querySelectorAll('.l-now')],marks=[...root.querySelectorAll('[data-at]')],segs=[...root.querySelectorAll('[data-a]')],hands=[...root.querySelectorAll('.l-hand')];
 let t=0,last=0,playing=!still.matches,seen=false,raf=0;
 function draw(){const c=Math.min(LEN,Math.max(0,t));
  for(const m of marks)m.toggleAttribute('data-on',c>=+m.dataset.at);
  for(const s of segs){const a=+s.dataset.a,b=+s.dataset.b,k=+s.dataset.k;s.setAttribute(s.dataset.dim,Math.max(0,Math.min(c,b)-a)*k)}
  for(const h of hands){const p=c*h.dataset.k;h.setAttribute('transform',h.dataset.dim==='width'?`translate(${p} 0)`:`translate(0 ${p})`)}
  for(const o of outs)o.textContent=(c/60|0)+':'+String(Math.floor(c%60)).padStart(2,'0')}
 function tick(now){raf=0;t+=Math.min(.1,(now-(last||now))/1000)*60;last=now;if(t>LEN+HOLD*60)t=0;draw();wake()}
 function wake(){if(playing&&seen&&!raf)raf=requestAnimationFrame(tick);if(!(playing&&seen))last=0}
 function set(p){playing=p;last=0;btn.textContent=p?'Pause':'Play';btn.setAttribute('aria-label',(p?'Pause':'Play')+' the clock');wake()}
 btn.onclick=()=>set(!playing);
 new IntersectionObserver(x=>{seen=x[0].isIntersecting;wake()},{threshold:.25}).observe(root.querySelector('.l-clock'));
 const calm=()=>{if(still.matches){t=LEN;set(false)}btn.hidden=still.matches;root.classList.toggle('l-stilled',still.matches);draw()};
 still.addEventListener('change',calm);calm();root.seek=x=>{t=x;set(false);draw()};
});
}
