// Drawings of the four sections below the graph. Same parts as the first two: box = script, cut corners = agent,
// circle = judge, diamond = branch, octagon = a stop for you, sheet = something written.
module.exports=({esc,edge,plain,join,T,oct,node,box,check,judge,dia,stop,sheet})=>{
const svg=(cls,w,h,s)=>`<svg class="graph ${cls}" viewBox="0 0 ${w} ${h}" aria-hidden="true">${s}</svg>`;
const lines=(x,y,a,step,c,anchor)=>a.map((s,i)=>T(x,y+i*step,s,c,anchor)).join('');
const cut=(x,y,w,h,c)=>`M${x+c} ${y}H${x+w-c}L${x+w} ${y+c}V${y+h-c}L${x+w-c} ${y+h}H${x+c}L${x} ${y+h-c}V${y+c}Z`;
const out={};

// ---- glyphs at the head of the five explanations
const gl=s=>`<svg class="gl" viewBox="-26 -22 52 44" width="52" height="44" aria-hidden="true">${s}</svg>`;
const g={agent:`<path class="s agent" d="${cut(-24,-16,48,32,8)}"/>`,script:`<path class="s" d="M-16 -16H16V16H-16Z"/><path class="g" d="M-8 0l5.5 6.5L8 -7"/>`,
 judge:`<circle class="s" r="19"/><path class="g" d="M-12 0Q0 -14 12 0Q0 14 -12 0Z"/><circle class="gf" r="4"/>`,branch:`<path class="s" d="M0 -20L20 0L0 20L-20 0Z"/>`,you:`<path class="s agent" d="${oct(0,0,19)}"/>`};
const W=[['draft','agent','Claude Code does a step.','It rewrites the sections you named.'],['check2','script','A script checks the result.','Always before the judge.'],['judge1','judge','A second AI judges it.','It didn’t write it. Problems go back with the reason.'],['branch','branch','Code picks the branch.','Never the agent that did the work.'],['you','you','The run stops for you.','Say yes, or send it back.']];
out.why=W.map(w=>`<li data-why="${w[0]}" class="n">${gl(g[w[1]])}<p><strong>${w[2]}</strong> ${w[3]}</p></li>`).join('');

// ---- 43 tests, one of them empty
{let s='';for(let i=0;i<43;i++){const x=(i%11)*44+2,y=(i/11|0)*44+2;s+=i===29?`<path class="void" d="M${x} ${y}h34v34h-34z"/>`:`<path class="s" d="M${x} ${y}h34v34h-34z"/><path class="g" d="M${x+9} ${y+17}l6 7l11 -14"/>`}
out.tests=svg('tests',480,172,s)}

// ---- the real run on its clock
const back='<path class="g" d="M9 8V-1Q9 -6 4 -6H-8M-2 -12L-8 -6L-2 0"/>',tick='<path class="g" d="M-9 0l6 7L9 -8"/>';
const M=[[29,'0:29','script, sent back',['The task note names a folder','it hadn’t listed.'],'back',`<path class="s" d="M-19 -19H19V19H-19Z"/>${back}`],
 [271,'4:31','stop, asked',['A test command can’t start.','Answered in 34 seconds.'],'wait',`<path class="s agent" d="${oct(0,0,22)}"/><text class="b" y="8" text-anchor="middle">?</text>`],
 [493,'8:13','fresh reviewer, sent back',['Finds the test that','proves nothing.'],'back',`<path class="s agent" d="${cut(-28,-20,56,40,9)}"/>${back}`],
 [568,'9:28','agent, fixed',['The test now','does its job.'],'pass',`<path class="s agent" d="${cut(-28,-20,56,40,9)}"/>${tick}`],
 [672,'11:12','done',['Checked once more','and handed over.'],'pass',`<path class="s" d="M-18 -23H8L18 -13V23H-18Z"/>${tick}`]];
{const k=2,y=214,h=52,mid=y+h/2;let s=`<path class="s" d="M0 ${y}H1344V${y+h}H0Z"/>`;
 const seg=(a,b,c)=>`<rect class="${c}" data-a="${a}" data-b="${b}" data-k="${k}" data-dim="width" x="${a*k}" y="${y}" height="${h}" width="${(b-a)*k}"/>`;
 s+=seg(0,672,'work')+seg(271,305,'ask')+`<path class="s hollow" d="M0 ${y}H1344V${y+h}H0Z"/>`;
 for(let m=0;m<=11;m++)s+=`<path class="min" d="M${m*60*k} ${y+h-15}V${y+h}"/>`+T(m*60*k,y+h+24,m+(m===11?' min':''),'m',m?'middle':'start');
 
 M.forEach(([sec,t,who,d,st,gy],i)=>{const x=sec*k,up=i%2===0,gx=sec===672?x-23:x,l=sec>=480&&up,tx=x+(l?-16:16),an=l?'end':'start',ty=up?62:356;
  s+=`<g class="n mark ${st}" data-at="${sec}"><path class="flag" d="M${x} ${up?32:mid}V${up?mid:452}"/>`+T(tx,ty,t,'time',an)+T(tx,ty+32,who,'b',an)+lines(tx,ty+59,d,25,'m',an)+`<g transform="translate(${gx} ${mid})">${gy}</g></g>`});
 s+=`<g class="hand" data-k="${k}" data-dim="width"><path class="hl" d="M0 ${y-14}V${y+h+8}"/><path class="plate" d="M-40 ${y-48}H40V${y-14}H9L0 ${y-3}L-9 ${y-14}H-40Z"/><text class="now inv" x="0" y="${y-23}" text-anchor="middle">0:00</text></g>`;
 out.clock=svg('wide',1344,464,s)}
{const k=1.1,x=26,w=48,mid=x+w/2;const H=672*k;let s=`<path class="s" d="M${x} 0H${x+w}V${H}H${x}Z"/>`;
 const seg=(a,b,c)=>`<rect class="${c}" data-a="${a}" data-b="${b}" data-k="${k}" data-dim="height" x="${x}" y="${a*k}" width="${w}" height="${(b-a)*k}"/>`;
 s+=seg(0,672,'work')+seg(271,305,'ask')+`<path class="s hollow" d="M${x} 0H${x+w}V${H}H${x}Z"/>`;
 for(let m=0;m<=11;m++)s+=`<path class="min" d="M${x} ${m*60*k}h13"/>`+(m<11||1?T(x-8,m*60*k+(m?6:14),String(m),'m','end'):'');
 
 M.forEach(([sec,t,who,d,st,gy])=>{const y=sec*k,tx=110,o=sec===493?-24:0,gyy=sec===672?y-26:y;
  s+=`<g class="n mark ${st}" data-at="${sec}"><path class="flag" d="M${x+w} ${y}H${o?92:104}${o?`V${y+o}H104`:''}"/>`+T(tx,y+o+9,t,'time')+T(tx,y+o+32,who,'b')+lines(tx,y+o+54,sec===29?['The task note names','a folder it hadn’t listed.']:d,21,'m')+`<g transform="translate(${mid} ${gyy})">${gy}</g></g>`});
 s+=`<g class="hand" data-k="${k}" data-dim="height"><path class="hl" d="M${x-6} 0H${x+w+8}"/><path class="plate" d="M${x-6} 0h${w+12}v28h${-w-12}z"/><text class="now inv" x="${mid}" y="21" text-anchor="middle">0:00</text></g>`;
 out.clock+=svg('tall',350,H+84,s)}

// ---- 8,397 checks: every stream is as thick as its share
const N=[6411,1582,404];
{const k=.032,[a,b,c]=N.map(n=>n*k),top=200,t=a+b+c,bot=top+t,by=top+b/2,ay=top+b+a/2,cy=bot-c/2;
 const X0=430,X1=600,lx=190,ly=70;
 let s=`<path class="s" d="M0 ${top}H${X0}V${bot}H0Z"/>`;
 // back: out of the check, up and round into the start
 s+=`<path class="fb" stroke-width="${b}" d="M${X1} ${by}H760V${ly}H${lx}V${top-24}"/><path class="fbf" d="M${lx-b/2} ${top-25}h${b}L${lx} ${top+16}Z"/>`;
 s+=`<path class="fa" d="M${X1} ${ay-a/2}H1262L1344 ${ay}L1262 ${ay+a/2}H${X1}Z"/>`;
 s+=`<path class="fc" stroke-width="${c}" d="M${X1} ${cy}H700V560"/>`;
 s+=`<path class="s" d="M${X0} ${top-14}H${X1}V${bot+14}H${X0}Z"/><path class="g big" d="M${X0+32} ${top+t/2+2}l36 42l64 -82"/>`+T(44,top+t/2+18,'8,397','num huge')+T(48,top+t/2+78,'checks','num mid');
 s+=T(830,ay+18,'6,411','num huge inv')+T(1072,ay+17,'went on','num mid inv');
 s+=T(lx+40,ly+14,'1,582','num mid inv')+T(lx+144,ly+11,'sent back with the reason and tried again','b inv');
 s+=`<path class="s agent fco" d="${oct(700,604,50)}"/><text class="num mid inv" x="700" y="619" text-anchor="middle">?</text>`+T(630,602,'404','num mid','end')+T(630,632,'stopped to ask','b','end');
 out.share=svg('wide',1344,660,s)}
{const k=.026,[a,b,c]=N.map(n=>n*k),L=66,t=a+b+c,R=L+t,bx=L+b/2,ax=L+b+a/2,cx=R-c/2,Y0=150,Y1=262;
 let s=`<path class="s" d="M${L} 0H${R}V${Y0}H${L}Z"/>`;
 s+=`<path class="fb" stroke-width="${b}" d="M${bx} ${Y1}V320H${b/2} V56H${L-16}"/><path class="fbf" d="M${L-17} ${56-b/2}v${b}L${L+16} 56Z"/>`;
 s+=`<path class="fa" d="M${ax-a/2} ${Y1}V500L${ax} 552L${ax+a/2} 500V${Y1}Z"/><path class="fc" stroke-width="${c}" d="M${cx} ${Y1}V296H316V352"/>`;
 s+=`<path class="s" d="M${L-10} ${Y0}H${R+10}V${Y1}H${L-10}Z"/><path class="g big" d="M154 207l17 20l32 -41"/>`+T(R-14,96,'8,397','num huge','end')+T(R-14,126,'checks','num small','end');
 s+=T(ax,410,'6,411','num huge inv','middle')+T(ax,446,'went on','num small inv','middle');
 s+=T(0,382,'1,582','num mid2')+lines(0,406,['sent back','with the','reason and','tried again'],21,'m');
 s+=`<path class="s agent fco" d="${oct(316,384,32)}"/><text class="num mid2 inv" x="316" y="395" text-anchor="middle">?</text>`+T(350,450,'404','num mid2','end')+T(350,474,'stopped','m','end')+T(350,495,'to ask','m','end');
 out.share+=svg('tall',350,554,s)}

// ---- what you can use it for: nothing has run, so nothing has colour
const small=(h,s)=>svg('small',290,h,s),x=146;
const ed=p=>edge('',p),ab=(y,l,s)=>s?box('',x,y,140,56,l,s,1):node('',`<path class="s agent" d="${cut(x-70,y-22,140,44,12)}"/>`+T(x,y+7,l,'b','middle'));
// one long version to stand beside the tall graphs, one short version for the phone
const two=f=>f(0).replace('graph small','graph small long')+f(1).replace('graph small','graph small short');
const notes=p=>{const [c,j,a,d]=p?[97,170,266,331]:[162,300,448,635];return {c,j,a,d,h:p?364:668,e:ed([[x,56],[x,c-15]])+ed([[x,c+15],[x,j-20]])+ed([[x,j+20],[x,d-33]])+ed([[x-20,j],[38,j],[38,28],[x-70,28]])}};
out.g1=two(p=>{const n=notes(p);return small(n.h,n.e+join([[x-15,n.c],[38,n.c]])+ed([[x+20,n.j],[248,n.j],[248,n.a-40]])+
 ab(28,'draft','Claude Code')+check('',x,n.c)+T(x+24,n.c+6,'check','m')+judge('',x,n.j)+T(x+26,n.j-10,'judge','m')+stop('',248,n.a,38,'asks','you')+T(248,n.a+64,'can’t confirm','m','middle')+sheet('',x,n.d,64,62,'done'))});
{const l=30,r=262;out.g2=small(640,ed([[x,48],[x,64]])+ed([[x,94],[x,116]])+ed([[x,172],[x,190]])+ed([[x,220],[x,238]])+ed([[x,278],[x,300]])+ed([[x,352],[x,378]])+ed([[x,434],[x,452]])+ed([[x,492],[x,510]])+ed([[x,582],[x,604]])+
 join([[x-15,205],[l+18,205]])+ed([[x-20,258],[l+18,258],[l+18,152],[x-70,152]])+ed([[x+26,326],[r,326],[r,635],[x+32,635]])+ed([[x-36,546],[l-14,546],[l-14,132],[x-70,132]])+
 node('',`<path class="s" d="M${x-70} 0h140v48h-140z"/>`+T(x,31,'outline','b','middle'))+check('',x,79)+ab(144,'draft','Claude Code')+check('',x,205)+judge('',x,258)+dia('',x,326,26)+T(x+34,316,'minor','m')+T(x+14,368,'major','m')+ab(406,'review','Claude Code')+judge('',x,472)+stop('',x,546,36,'asks','you')+sheet('',x,635,64,62,'done')).replace('0 0 290 640','0 0 290 668')}
out.g3=two(p=>{const G=p?28:51,t=22,a=44+G+38,di=a+38+G+22,pl=di+44+G,co=pl+44+G,re=co+44+G,d=p?re+22+G+31:635;
 return small(d+33,ed([[x,44],[x,a-38]])+ed([[x,a+38],[x,di-22]])+ed([[x,di+22],[x,pl-22]])+ed([[x,pl+22],[x,co-22]])+ed([[x,co+22],[x,re-22]])+ed([[x,re+22],[x,d-31]])+
 ed([[x+70,t],[272,t],[272,co],[x+70,co]])+ed([[x-70,re],[24,re],[24,pl],[x-70,pl]])+ed([[24,co],[x-70,co]])+
 ab(t,'triage')+stop('',x,a,38,'asks','you')+ab(di,'discovery')+ab(pl,'plan')+ab(co,'code')+ab(re,'review')+sheet('',x,d,64,62,'done')+T(263,a-5,'small','m','end')+T(263,a+15,'fix','m','end'))});
out.g4=two(p=>{const n=notes(p);return small(n.h,`<g class="dash">`+n.e+
 `<path class="s" d="${cut(x-70,0,140,56,14)}"/><path class="s" d="M${x-15} ${n.c-15}h30v30h-30z"/><circle class="s" cx="${x}" cy="${n.j}" r="20"/><path class="s" d="M${x-32} ${n.d-31}h52l12 12v50h-64z"/></g>`)});

// ---- what is what, on your computer
const folder=(X,Y,w,h)=>`<path class="s" d="M${X} ${Y}h${w*.34}l14 16H${X+w}V${Y+h}H${X}Z"/>`;
const sheets=(X,Y,w,h)=>[20,10,0].map(o=>`<path class="s" d="M${X+o} ${Y-o}h${w-14}l14 14v${h-14}h${-w}z"/>`).join('');
const agents=(X,Y,w,h)=>[20,10,0].map(o=>`<path class="s agent" d="${cut(X+o,Y-o,w,h,16)}"/>`).join('');
const wf=(X,Y,w,h)=>folder(X,Y,w,h)+T(X+w/2,Y+h/2+4,'Your workflow','t','middle')+lines(X+w/2,Y+h/2+29,['Python and prompts','in a folder'],21,'m','middle');
const tg=(X,Y,w,h)=>`<path class="plate" d="M${X} ${Y}h${w}v${h}h${-w}z"/>`+T(X+w/2,Y+h/2-12,'tempergraph','t inv','middle')+lines(X+w/2,Y+h/2+15,['runs the graph,','checks, decides'],22,'m inv','middle');
const cc=(X,Y,w,h)=>agents(X,Y,w,h)+T(X+w/2,Y+h/2-12,'Claude Code','t','middle')+lines(X+w/2,Y+h/2+14,['one fresh session per','agent step or judge'],21,'m','middle');
const rec=(X,Y,w,h)=>sheets(X,Y,w,h)+T(X+w/2,Y+h/2,'Records','t','middle')+T(X+w/2,Y+h/2+27,'files on your machine','m','middle');
out.parts=svg('wide',900,540,`<path class="s screen" d="M66 6H834V486H66Z"/><path class="s base2" d="M2 486H898V506L868 532H32L2 506Z"/><path class="g" d="M376 486V492L388 502H512L524 492V486"/>`+
 ed([[222,184],[222,290]])+ed([[344,330],[430,330],[430,126],[536,126]])+ed([[344,384],[536,384]])+
 wf(100,56,244,128)+tg(100,290,244,132)+cc(536,68,250,116)+rec(536,330,250,108)+
 T(236,243,'is read by','m')+T(444,114,'starts','m')+T(444,372,'writes','m'))+
 svg('tall',350,692,`<path class="s base2" d="M145 634h60v28h60v24H85v-24h60z"/><path class="s screen" d="M5 5H345V634H5Z"/>`+
 ed([[196,140],[196,190]])+ed([[196,300],[196,368]])+ed([[76,250],[40,250],[40,564],[76,564]])+
 wf(76,28,240,112)+tg(76,190,240,110)+cc(76,390,240,100)+rec(76,520,240,88)+
 T(210,171,'is read by','m')+T(210,332,'starts','m')+T(50,340,'writes','m'));
return out};
