// Draws the pictures of the temperspec and Build a workflow pages into site/_partials/.
// Run it after changing a drawing: node site/tools/drawings/pages.js
const fs=require('fs'),path=require('path');
const {plain,T,oct,box,check,judge,dia,stop,sheet,edge,prefix}=require('./parts.js');
let n=0;const arrow=pts=>edge('x'+n++,pts);
const svg=(cls,w,h,s)=>`<svg class="graph ${cls}" viewBox="0 0 ${w} ${h}" aria-hidden="true">${s}</svg>`;
const stack=(x,y,w,h)=>[12,6].map(d=>box('',x+d,y-d,w,h,'','',1).replace(/<text.*?<\/text>/g,'')).join('');
const out={};
// glyphs beside a line of text
const gl=s=>`<svg class="gl" viewBox="-26 -22 52 44" width="52" height="44" aria-hidden="true">${s}</svg>`;
const G={sheet:`<path class="s" d="M-15 -20H7L15 -12V20H-15Z"/><path class="g thin" d="M7 -20V-12H15M-8 -3H8M-8 4H8M-8 11H4"/>`,
 agent:`<path class="s agent" d="M-16 -16H16L24 -8V8L16 16H-16L-24 8V-8Z"/>`,script:`<path class="s" d="M-16 -16H16V16H-16Z"/><path class="g" d="M-8 0l5.5 6.5L8 -7"/>`,
 judge:`<circle class="s" r="19"/><path class="g" d="M-12 0Q0 -14 12 0Q0 14 -12 0Z"/><circle class="gf" r="4"/>`,you:`<path class="s agent" d="${oct(0,0,19)}"/>`,
 none:`<path class="s" stroke-dasharray="5 5" d="M-16 -16H16V16H-16Z"/>`};
for(const k in G)out['glyph-'+k]=gl(G[k]);
// ---- temperspec: the whole graph
{const y=210;out['spec-graph']=svg('wide',1344,400,
 arrow([[52,y],[84,y]])+arrow([[210,y],[262,y]])+T(236,y-12,'gaps','m','middle')+arrow([[394,y],[424,y]])+arrow([[504,y],[534,y]])+arrow([[664,y],[694,y]])+arrow([[814,y],[884,y]])+arrow([[1014,y],[1036,y]])+arrow([[1068,y],[1098,y]])+arrow([[1228,y],[1246,y]])+arrow([[1286,y],[1300,y]])+
 arrow([[147,176],[147,70],[949,70],[949,162]])+T(548,56,'a small fix','m','middle')+
 arrow([[1163,176],[1163,116],[980,116],[980,162]])+T(1072,104,'a problem: back once','m','middle')+
 arrow([[1266,232],[1266,330],[147,330],[147,248]])+T(706,356,'something the task asked for is missing: back to the start','m','middle')+
 `<path class="s" d="M6 ${y-32}H40L52 ${y-20}V${y+32}H6Z"/><path class="g thin" d="M16 ${y-12}H34M16 ${y}H42M16 ${y+12}H42"/>`+T(29,y+58,'your task','m','middle')+
 box('',147,y,124,68,'triage','sorts it',1)+stack(328,y,124,64)+box('',328,y,124,64,'read','one per gap',1)+stop('',464,y,40,'asks','you')+box('',599,y,128,68,'specs','what it does',1)+box('',754,y,118,68,'plan','names tests',1)+stack(949,y,124,64)+box('',949,y,124,64,'code','tests first',1)+check('',1052,y,16)+T(1052,y+42,'your tests','m','middle')+box('',1163,y,128,68,'review','fresh reader',1)+judge('',1266,y,20)+
 `<path class="s" d="M1302 ${y-32}H1330L1342 ${y-20}V${y+32}H1302Z"/>`+T(1342,y-44,'pull request','m','end'))+
 (()=>{const x=165;return svg('tall',350,1010,
 arrow([[x,66],[x,96]])+arrow([[x,160],[x,204]])+T(x+10,184,'gaps','m')+arrow([[x,264],[x,290]])+arrow([[x,370],[x,396]])+arrow([[x,460],[x,486]])+arrow([[x,550],[x,596]])+arrow([[x,656],[x,678]])+arrow([[x,710],[x,736]])+arrow([[x,800],[x,824]])+arrow([[x,866],[x,892]])+
 arrow([[229,128],[320,128],[320,612],[244,612]])+T(312,150,'a small','m','end')+T(312,168,'fix','m','end')+arrow([[229,768],[292,768],[292,644],[244,644]])+T(300,700,'back','m')+T(300,718,'once','m')+arrow([[143,846],[26,846],[26,128],[101,128]])+T(36,700,'something','m')+T(36,718,'missing','m')+
 `<path class="s" d="M${x-24} 2H${x+12}L${x+24} 14V66H${x-24}Z"/><path class="g thin" d="M${x-14} 24H${x+4}M${x-14} 36H${x+14}M${x-14} 48H${x+14}"/>`+T(x+36,40,'your task','m')+box('',x,128,128,62,'triage','sorts it',1)+stack(x,234,128,60)+box('',x,234,128,60,'read','one per gap',1)+stop('',x,330,40,'asks','you')+box('',x,428,128,62,'specs','what it does',1)+box('',x,518,128,62,'plan','names tests',1)+stack(x,626,128,60)+box('',x,626,128,60,'code','tests first',1)+check('',x,694,16)+T(x-26,699,'','m','end')+box('',x,768,128,62,'review','fresh reader',1)+judge('',x,846,20)+`<path class="s" d="M${x-24} 894H${x+12}L${x+24} 906V958H${x-24}Z"/>`+T(x,984,'pull request','m','middle'))})()}
// ---- temperspec: where the money went
{const R=[['Specs',1571],['Coding by phase',737],['Reading for gaps',707],['Planning',603],['Coding',575],['Review',245],['Triage, final check',160]];
 out['spec-cost']=`<ul class="cost">`+R.map(([a,b])=>`<li><span>${a}</span><i style="--w:${(b/1571*100).toFixed(1)}%"></i><b>$${b.toLocaleString('en-US')}</b></li>`).join('')+`</ul>`}
// ---- build: worked out backwards
{const y=120;out['build-back']=svg('wide',1272,212,
 arrow([[234,y],[262,y]])+arrow([[295,y],[460,y]])+arrow([[680,y],[710,y]])+arrow([[758,y],[900,y]])+arrow([[988,y],[1130,y]])+
 box('',118,y,232,76,'collect the numbers','script')+check('',278,y,17)+box('',570,y,220,76,'write the summary','Claude Code',1)+judge('',734,y,24)+stop('',944,y,44,'asks','you')+sheet('',1200,y,136,92)+T(1200,y+2,'the report','b','middle')+T(1200,y+24,'goes out','m','middle')+
 T(278,y+66,'do they match the sheet?','m','middle')+T(734,y+66,'does it say what they say?','m','middle')+T(944,y+74,'yes or no','m','middle')+
 [[1200,'1'],[944,'2'],[652,'3'],[198,'4']].map(([x,k])=>`<circle class="gf" cx="${x}" cy="28" r="16"/>`+T(x,35,k,'b num-on','middle')).join('')+arrow([[1180,28],[966,28]])+arrow([[922,28],[674,28]])+arrow([[630,28],[220,28]]))+
 (()=>{const x=120;return svg('tall',350,640,arrow([[x,74],[x,100]])+arrow([[x,134],[x,204]])+arrow([[x,274],[x,302]])+arrow([[x,346],[x,404]])+arrow([[x,484],[x,540]])+
 box('',x,40,204,68,'collect the numbers','script')+check('',x,117,16)+T(x+28,114,'do they match','m')+T(x+28,132,'the sheet?','m')+box('',x,239,204,68,'write the summary','Claude Code',1)+judge('',x,324,22)+T(x+32,321,'does it say','m')+T(x+32,339,'what they say?','m')+stop('',x,444,40,'asks','you')+T(x+52,450,'yes or no','m')+sheet('',x,586,140,84)+T(x,583,'the report','b','middle')+T(x,605,'goes out','m','middle')+
 [[586,'1'],[444,'2'],[290,'3'],[78,'4']].map(([v,k])=>`<circle class="gf" cx="318" cy="${v}" r="16"/>`+T(318,v+7,k,'b num-on','middle')).join('')+arrow([[318,566],[318,466]])+arrow([[318,422],[318,312]])+arrow([[318,268],[318,100]]))})()}
const dir=path.join(__dirname,'../../_partials');
for(const k in out)fs.writeFileSync(path.join(dir,k+'.html'),prefix(out[k]).replace(/ data-[ne]="[^"]*"/g,'')+'\n');
// the files of a package, as the docs draw them
const D=path.join(__dirname,'../../../plugins/tempergraph/docs/guides/diagrams/');
fs.writeFileSync(path.join(dir,'build-package.html'),['','-tall'].map(f=>fs.readFileSync(D+'package'+f+'.svg','utf8').replace(/<style>.*?<\/style>\n|<rect class="l-bgr"[^>]*\/>\n/gs,'').replace('<svg ',`<svg class="l-graph ${f?'l-tall':'l-wide'}" aria-hidden="true" `)).join(''));
