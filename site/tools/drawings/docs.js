// Draws the diagrams of the guides, each in two forms: NAME.svg for a wide page and for GitHub, NAME-tall.svg for a
// phone, into plugins/tempergraph/docs/guides/diagrams/. site/docsgen.py puts both in the page.
// Run it after changing a drawing: node site/tools/drawings/docs.js
const fs=require('fs'),path=require('path');
const {esc,plain,T,oct,box,check,judge,dia,sheet,prefix}=require('./parts.js');
const arrow=(pts,c='')=>{const [a,z]=pts.slice(-2),g=Math.atan2(z[1]-a[1],z[0]-a[0]),q=[z[0]-2*Math.cos(g),z[1]-2*Math.sin(g)];
  return `<g class="e ${c}"><path class="base" d="M${pts.map(p=>p.join(' ')).join('L')}"/><path class="tip" transform="translate(${q.map(v=>+v.toFixed(1))}) rotate(${Math.round(g*180/Math.PI)})" d="M0 0L-13 -7.5V7.5Z"/></g>`};
const you=(x,y,r,a,b)=>`<path class="s agent" d="${oct(x,y,r)}"/>`+(b?T(x,y-2,a,'b','middle')+T(x,y+17,b,'b','middle'):T(x,y+6,a,'b','middle'));
const paper=(x,y,w,h,a,b)=>sheet('',x,y,w,h)+T(x,y+(b?-2:6),a,'b','middle')+(b?T(x,y+18,b,'m','middle'):'');
const plate=(x,y,w,h,a,b)=>`<path class="plate" d="M${x-w/2} ${y-h/2}h${w}v${h}h${-w}Z"/>`+T(x,y+(b?-3:6),a,'b inv','middle')+(b?T(x,y+18,b,'m inv','middle'):'');
const folder=(x,y,w,h,a,b)=>`<path class="s" d="M${x-w/2} ${y-h/2}h${w*.38}l10 10H${x+w/2}V${y+h/2}H${x-w/2}Z"/>`+T(x,y+3,a,'b','middle')+T(x,y+22,b,'m','middle');
const many=(x,y,w,h)=>[10,5].map(d=>box('',x+d,y-d,w,h,'','',1).replace(/<text.*?<\/text>/g,'')).join('');
const small=(x,y,w,h,c=6)=>`<path class="s agent" d="M${x-w/2+c} ${y-h/2}h${w-2*c}l${c} ${c}v${h-2*c}l${-c} ${c}h${-(w-2*c)}l${-c} ${-c}v${-(h-2*c)}Z"/>`;
const A={};
// ---- what runs where
A.architecture={
 wide:[640,420,arrow([[284,52],[197,52]])+T(240,42,'ask','m','middle')+arrow([[112,86],[112,132],[270,132],[270,166]])+T(122,152,'runs the command','m')+arrow([[320,88],[320,166]])+T(330,120,'or type it yourself','m')+
  arrow([[174,208],[230,208]])+arrow([[408,208],[462,208]])+T(435,196,'starts','m','middle')+arrow([[320,250],[320,312]])+T(330,288,'saves','m')+arrow([[402,350],[468,350]],'dash')+
  box('',112,52,170,66,'Claude Code','with the plugin',1)+you(320,52,36,'you')+folder(92,208,164,80,'workflow','a folder you wrote')+plate(320,208,176,84,'tempergraph','walks the graph')+many(546,208,160,72)+box('',546,208,160,72,'Claude Code','fresh session each',1)+
  paper(320,350,164,72,'.tempergraph/','state and records')+box('',550,350,164,66,'review','after the run',1)],
 tall:[350,660,arrow([[74,40],[122,40]])+T(98,30,'ask','m','middle')+arrow([[190,74],[190,216]])+T(180,112,'runs the','m','end')+T(180,130,'command','m','end')+arrow([[40,78],[40,176],[110,176],[110,216]])+T(50,166,'or type it','m')+arrow([[290,178],[290,186],[262,186],[262,216]])+
  you(40,42,34,'you')+box('',210,42,172,64,'Claude Code','with the plugin',1)+folder(276,138,140,76,'workflow','you wrote it')+plate(175,256,226,78,'tempergraph','walks the graph')+arrow([[175,295],[175,331]])+T(187,320,'starts','m')+arrow([[62,256],[26,256],[26,482],[80,482]])+T(36,426,'saves','m')+arrow([[175,520],[175,568]],'dash')+
  many(180,378,190,70)+box('',180,378,190,70,'Claude Code','a fresh session each',1)+paper(175,482,186,72,'.tempergraph/','state and records')+box('',175,604,186,66,'review','after the run',1)]};
// ---- one run
A.run={
 wide:[640,385,arrow([[176,90],[208,90]])+arrow([[240,90],[282,90]])+arrow([[412,90],[436,90]])+arrow([[466,90],[488,90]])+arrow([[532,90],[552,90]])+
  arrow([[224,106],[224,172]])+T(224,194,'not ready','m','middle')+T(224,214,'exit 2, nothing spent','m','middle')+
  arrow([[584,60],[584,24],[347,24],[347,54]])+T(466,16,'next step, try again or go back','m','middle')+
  arrow([[584,122],[584,306]])+T(594,240,'last','m')+T(594,258,'step','m')+arrow([[572,110],[572,150],[440,150],[440,190]])+T(396,266,'exit 3','m','end')+
  arrow([[560,330],[494,330]])+arrow([[356,330],[290,330]])+
  plate(94,90,160,44,'tempergraph run')+check('',224,90,16)+T(224,62,'ready?','m','middle')+box('',347,90,128,66,'work','agent or script',1)+check('',451,90,15)+judge('',510,90,21)+dia('',584,90,32)+T(622,132,'gate','m','middle')+
  T(451,128,'check','m','middle')+T(510,128,'judge','m','middle')+you(440,228,37,'asks','you')+judge('',584,330,24)+T(584,374,'the whole result','m','middle')+box('',425,330,136,66,'finalizer','your code')+paper(222,330,132,78,'result','exit 0')],
 tall:[350,720,arrow([[150,44],[150,80]])+arrow([[166,98],[222,98]])+T(230,94,'not ready: exit 2,','m')+T(230,114,'nothing spent','m')+arrow([[150,116],[150,146]])+arrow([[150,212],[150,230]])+arrow([[150,262],[150,284]])+arrow([[150,328],[150,350]])+
  arrow([[118,384],[24,384],[24,180],[82,180]])+T(34,290,'next,','m')+T(34,308,'again','m')+T(34,326,'or back','m')+arrow([[182,384],[246,384]])+T(286,444,'exit 3','m','middle')+arrow([[150,418],[150,464]])+T(160,446,'last step','m')+arrow([[150,512],[150,542]])+arrow([[150,608],[150,634]])+
  plate(150,24,180,42,'tempergraph run')+check('',150,98,16)+T(124,103,'ready?','m','end')+box('',150,180,136,64,'work','agent or script',1)+check('',150,246,15)+T(174,251,'check','m')+judge('',150,306,21)+T(180,311,'judge','m')+dia('',150,384,32)+T(184,364,'gate','m')+you(286,384,37,'asks','you')+judge('',150,488,23)+T(182,494,'the whole result','m')+box('',150,575,136,64,'finalizer','your code')+paper(150,674,136,76,'result','exit 0')]};
// ---- inside one gate
A.gate={
 wide:[640,350,arrow([[130,100],[174,100]])+arrow([[206,100],[266,100]])+T(236,90,'passed','m','middle')+arrow([[312,100],[358,100]])+arrow([[478,100],[528,100]])+T(500,90,'pass','m','middle')+
  arrow([[388,68],[388,26],[72,26],[72,66]])+T(232,18,'try again, with the reasons','m','middle')+arrow([[190,116],[190,176],[376,176],[376,136]])+T(200,168,'failed: no judge runs','m')+
  arrow([[460,132],[460,222]])+T(470,184,'no answer, or tries spent','m')+arrow([[404,132],[404,310],[150,310]])+T(277,302,'the fault is earlier','m','middle')+
  box('',72,100,116,64,'step','agent or script',1)+check('',190,100,16)+T(190,72,'check','m','middle')+judge('',290,100,22)+T(290,66,'judge','m','middle')+box('',418,100,120,64,'rule','code')+box('',582,100,108,64,'next','step',1)+you(460,260,37,'asks','you')+box('',82,310,136,62,'earlier step','starts again',1)],
 tall:[350,560,arrow([[160,68],[160,98]])+arrow([[160,132],[160,172]])+T(170,158,'passed','m')+arrow([[160,218],[160,252]])+arrow([[176,115],[272,115],[272,276],[222,276]])+T(282,176,'failed:','m')+T(282,194,'no judge','m')+T(282,212,'runs','m')+
  arrow([[98,284],[26,284],[26,36],[92,36]])+T(36,226,'try again,','m')+T(36,244,'with the','m')+T(36,262,'reasons','m')+arrow([[120,318],[120,350],[66,350],[66,386]])+T(56,350,'fault','m','end')+T(56,368,'earlier','m','end')+arrow([[160,318],[160,476]])+T(170,456,'pass','m')+arrow([[200,318],[200,350],[284,350],[284,382]])+T(284,476,'no answer,','m','middle')+T(284,494,'or tries spent','m','middle')+
  box('',160,36,132,62,'step','agent or script',1)+check('',160,115,16)+T(134,120,'check','m','end')+judge('',160,195,22)+T(128,201,'judge','m','end')+box('',160,285,122,64,'rule','code')+box('',68,418,130,62,'earlier step','starts again',1)+you(284,420,37,'asks','you')+box('',160,508,122,62,'next','step',1)]};
// ---- the states of a run
{const R=[['finished','exit 0','the last step passed','',(x,y)=>paper(x,y,150,62,'finished','exit 0')],
 ['paused','','a gate needs an answer','resume with an answer',(x,y)=>`<path class="s agent" d="${(()=>{const c=16,X=x-75,Y=y-31;return `M${X+c} ${Y}H${X+150-c}L${X+150} ${Y+c}V${Y+62-c}L${X+150-c} ${Y+62}H${X+c}L${X} ${Y+62-c}V${Y+c}Z`})()}"/>`+T(x,y-3,'paused','b','middle')+T(x,y+18,'exit 3','m','middle')],
 ['unfinished','','a crash, a stop, or the cost cap','resume',(x,y)=>box('',x,y,150,62,'unfinished','kept as it was')],
 ['stopped','','a stop rule, or failed tools','resume with retry',(x,y)=>box('',x,y,150,62,'stopped','exit 4 or 5')]];
A.states={
 wide:[640,430,R.map((r,i)=>{const y=52+i*108;return arrow([[160,y-(r[3]?12:0)],[482,y-(r[3]?12:0)]])+T(321,y-(r[3]?20:8),r[2],'m','middle')+(r[3]?arrow([[482,y+14],[160,y+14]],'dash')+T(321,y+33,r[3],'m','middle'):'')+r[4](560,y)}).join('')+plate(80,214,152,390,'running')+T(80,242,'saved after','m inv','middle')+T(80,261,'every part','m inv','middle')],
 tall:[350,520,R.map((r,i)=>{const y=44+i*126;return arrow([[92,y-(r[3]?11:0)],[190,y-(r[3]?11:0)]])+(r[3]?arrow([[190,y+13],[92,y+13]],'dash'):'')+r[4](268,y)+T(346,y+50,r[2],'m','end')+(r[3]?T(346,y+68,r[3],'m','end'):'')}).join('')+plate(48,250,84,476,'running')+T(48,276,'saved','m inv','middle')+T(48,294,'after','m inv','middle')+T(48,312,'every part','m inv','middle')]}}
// ---- the files of a package
{const F=[['workflow/…/__init__.py','the graph: steps, order, limits',(x,y)=>dia('',x,y,16)],['prompts/draft.md','what the agent is told',(x,y)=>small(x,y,36,26)],['workflow/…/checks.py','what a script tests',(x,y)=>check('',x,y,14)],['judges/draft.md','what the judge is told',(x,y)=>judge('',x,y,16)],['outcome.json','what a good result is',(x,y)=>sheet('',x,y,28,34)],['evals/','cases for checks and judges',(x,y)=>check('',x,y,14)],['tempergraph.json','its name and where it starts',(x,y)=>sheet('',x,y,28,34)]];
A.package={
 wide:[640,400,`<path class="s" d="M2 12h96l12 12H270V388H2Z"/>`+T(18,54,'release-notes-tgraph/','b')+F.map((f,i)=>{const y=98+i*43;return `<text class="c" x="18" y="${y+5}">${f[0]}</text><path class="lead" d="M${18+f[0].length*9+10} ${y}H318"/>`+f[2](342,y)+T(376,y+6,f[1],'m')}).join('')],
 tall:[350,560,T(2,24,'release-notes-tgraph/','b')+`<path class="base" d="M2 40H348"/>`+F.map((f,i)=>{const y=82+i*70;return f[2](24,y)+`<text class="c" x="60" y="${y-4}">${f[0]}</text>`+T(60,y+18,f[1],'m')}).join('')]}}
// ---- the improvement loop
A.improvement={
 wide:[640,345,T(2,28,'by itself','b')+arrow([[132,92],[172,92]])+arrow([[288,92],[328,92]])+arrow([[472,92],[512,92]])+`<path class="lead" d="M0 178H640"/>`+T(90,214,'when you ask','b')+
  arrow([[576,130],[576,238]],'dash')+arrow([[539,276],[506,276]],'dash')+arrow([[376,276],[346,276]],'dash')+arrow([[226,276],[194,276]],'dash')+arrow([[120,276],[66,276],[66,128]],'dash')+T(74,152,'next version','m')+
  plate(66,92,130,66,'a run','ends')+paper(230,92,114,74,'findings','')+box('',400,92,142,66,'review','finds causes',1)+paper(576,92,124,74,'issues','on GitHub')+you(576,276,37,'you','pick')+box('',441,276,128,66,'proposal','a small patch',1)+box('',286,276,118,66,'trial','old or new?',1)+you(158,276,36,'you','merge')+T(158,336,'a draft pull request','m','middle')],
 tall:[350,800,T(2,22,'by itself','b')+arrow([[190,94],[190,122]])+arrow([[190,190],[190,216]])+arrow([[190,282],[190,308]])+`<path class="lead" d="M0 404H350"/>`+T(246,434,'when','b')+T(246,455,'you ask','b')+arrow([[190,380],[190,436]],'dash')+arrow([[190,512],[190,538]],'dash')+arrow([[190,604],[190,630]],'dash')+arrow([[190,696],[190,718]],'dash')+arrow([[152,756],[52,756],[52,62],[120,62]],'dash')+T(62,490,'next','m')+T(62,508,'version','m')+
  plate(190,62,140,62,'a run','ends')+paper(190,157,130,64,'findings','')+box('',190,250,146,62,'review','finds causes',1)+paper(190,345,130,70,'issues','on GitHub')+you(190,474,37,'you','pick')+box('',190,571,146,62,'proposal','a small patch',1)+box('',190,663,146,62,'trial','old or new?',1)+you(190,757,37,'you','merge')+T(236,752,'a draft','m')+T(236,770,'pull request','m')]};
// ---- the kinds of step
{const ag=small,sc=(x,y,w,h)=>`<path class="s" d="M${x-w/2} ${y-h/2}h${w}v${h}h${-w}Z"/>`;
const K=[['Step','an agent works',(x,y)=>ag(x,y,48,34)],['Script','your code runs',(x,y)=>sc(x,y,46,34)],['Map','one step per item',(x,y)=>ag(x+6,y-6,40,28)+ag(x,y,40,28)+ag(x-6,y+6,40,28)],
 ['Council','several agents answer',(x,y)=>ag(x-14,y-12,24,18)+ag(x+14,y-12,24,18)+judge('',x,y+10,12)],['Contest','several try, one is kept',(x,y)=>ag(x-6,y-12,30,18)+ag(x-6,y+12,30,18)+`<path class="g" d="M${x+15} ${y+12}l4 5l8 -11"/>`],['Parallel','steps side by side',(x,y)=>ag(x-14,y,22,32)+ag(x+14,y,22,32)],
 ['Route','code picks the next step',(x,y)=>dia('',x,y,22)],['Switch','code picks a named path',(x,y)=>dia('',x-8,y,18)+plain([[x+10,y],[x+26,y-12]])+plain([[x+10,y],[x+26,y+12]])],['Subworkflow','a workflow as one step',(x,y)=>sc(x,y,50,38)+ag(x,y,28,20)],
 ['Ask','questions for you',(x,y)=>`<path class="s agent" d="${oct(x,y,21)}"/>`+T(x,y+7,'?','b','middle')],['Wait','an event from outside',(x,y)=>`<path class="s agent" d="${oct(x,y,21)}"/><path class="g" d="M${x} ${y-10}V${y}l8 6"/>`]];
const cell=(k,x,y)=>k[2](x+28,y)+T(x+66,y-3,k[0],'b')+T(x+66,y+17,k[1],'m');
A.kinds={wide:[640,420,K.map((k,i)=>cell(k,i%2*330,34+(i/2|0)*70)).join('')],tall:[350,730,K.map((k,i)=>cell(k,0,34+i*66)).join('')]}}
const css=`.l-bgr{fill:#fff}.l-base,.l-g,.l-lead{fill:none;stroke:#14181a}.l-base{stroke-width:2.2}.l-g{stroke-width:2.4}.l-lead{stroke-width:1.2}.l-s{fill:#fff;stroke:#14181a;stroke-width:2}.l-agent{stroke-width:3.6}.l-thin{stroke-width:2}.l-gf,.l-tip,.l-plate{fill:#14181a}.l-dash .l-base{stroke-dasharray:6 5}text{fill:#14181a;font-family:"D-DIN","DIN Alternate",Bahnschrift,Arial,sans-serif}.l-b{font-size:18px;font-weight:700}.l-m{font-size:15.5px}.l-c{font:15px Menlo,Consolas,monospace}.l-inv{fill:#fff}`;
const dir=path.join(__dirname,'../../../plugins/tempergraph/docs/guides/diagrams');
fs.mkdirSync(dir,{recursive:true});
for(const k in A)for(const f of ['wide','tall']){const [w,h,s]=A[k][f];
 fs.writeFileSync(path.join(dir,k+(f==='tall'?'-tall':'')+'.svg'),`<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -6 ${w+12} ${h+12}" width="${w+12}" height="${h+12}">\n<style>${css}</style>\n<rect class="l-bgr" x="-6" y="-6" width="${w+12}" height="${h+12}"/>\n${prefix(s).replace(/ data-n=""/g,'')}\n</svg>\n`)}
