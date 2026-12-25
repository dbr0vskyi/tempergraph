// Draws the pictures of the home page and writes them to site/_partials/home-*.html, which the page includes.
// Run it after changing a drawing: node site/tools/drawings/draw.js
// Every class it writes gets the prefix l- of site/assets/line.css.
const fs=require('fs'),path=require('path');
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');
// ---- drawing helpers
const edge=(id,pts)=>{const d='M'+pts.map(p=>p.join(' ')).join('L');const [a,z]=pts.slice(-2);
  const ang=Math.atan2(z[1]-a[1],z[0]-a[0])*180/Math.PI;
  return `<g class="e" data-e="${id}"><path class="base" d="${d}"/><path class="run" pathLength="1" d="${d}"/><path class="tip" transform="translate(${z}) rotate(${ang})" d="M0 0L-15 -8.5V8.5Z"/></g>`};
const plain=pts=>`<path class="base" d="M${pts.map(p=>p.join(' ')).join('L')}"/>`;
const join=(pts)=>{const [a,z]=pts.slice(-2);const g=Math.atan2(z[1]-a[1],z[0]-a[0]),q=[z[0]-3*Math.cos(g),z[1]-3*Math.sin(g)];return plain(pts)+`<path class="tip" transform="translate(${q}) rotate(${g*180/Math.PI})" d="M0 0L-15 -8.5V8.5Z"/>`};
const T=(x,y,s,c='',a='')=>`<text x="${x}" y="${y}" class="${c}"${a?` text-anchor="${a}"`:''}>${esc(s)}</text>`;
const oct=(x,y,r)=>{const k=r*.414;return `M${x-k} ${y-r}H${x+k}L${x+r} ${y-k}V${y+k}L${x+k} ${y+r}H${x-k}L${x-r} ${y+k}V${y-k}Z`};
const node=(id,inner)=>`<g class="n" data-n="${id}">${inner}</g>`;
const box=(id,x,y,w,h,l,s,agent,dy=0)=>{const c=14,X=x-w/2,Y=y-h/2;
  const d=agent?`M${X+c} ${Y}H${X+w-c}L${X+w} ${Y+c}V${Y+h-c}L${X+w-c} ${Y+h}H${X+c}L${X} ${Y+h-c}V${Y+c}Z`:`M${X} ${Y}H${X+w}V${Y+h}H${X}Z`;
  return node(id,`<path class="s ${agent?'agent':'script'}" d="${d}"/>`+T(x,y-3+dy,l,'b','middle')+T(x,y+18+dy,s,'m','middle'))};
const check=(id,x,y,r=15)=>node(id,`<path class="s" d="M${x-r} ${y-r}h${2*r}v${2*r}h${-2*r}Z"/><path class="g" d="M${x-r*.5} ${y}l${r*.35} ${r*.42}l${r*.65} ${-r*.85}"/>`);
const judge=(id,x,y,r=20)=>node(id,`<circle class="s" cx="${x}" cy="${y}" r="${r}"/><path class="g" d="M${x-r*.62} ${y}Q${x} ${y-r*.75} ${x+r*.62} ${y}Q${x} ${y+r*.75} ${x-r*.62} ${y}Z"/><circle class="gf" cx="${x}" cy="${y}" r="${r*.2}"/>`);
const dia=(id,x,y,r)=>node(id,`<path class="s" d="M${x} ${y-r}L${x+r} ${y}L${x} ${y+r}L${x-r} ${y}Z"/>`);
const stop=(id,x,y,r,a,c)=>node(id,`<path class="s agent" d="${oct(x,y,r)}"/>`+T(x,y-2,a,'b','middle')+T(x,y+18,c,'b','middle'));
const sheet=(id,x,y,w,h,l)=>{const X=x-w/2,Y=y-h/2,f=12;return node(id,`<path class="s" d="M${X} ${Y}H${X+w-f}L${X+w} ${Y+f}V${Y+h}H${X}Z"/><path class="g thin" d="M${X+w-f} ${Y}V${Y+f}H${X+w}"/>`+(l?T(x,y+8,l,'b','middle'):''))};
const lead=(id,y,x1,x2)=>`<path class="lead" data-n="${id}" d="M${x1} ${y}H${x2}"/><circle class="leadd" data-n="${id}" cx="${x1}" cy="${y}" r="3"/>`;
// code with **bold** parts
const code=(id,x,y,s,w,cw,h=28)=>`<g class="row" data-n="${id}"><rect x="${x-6}" y="${y-h/2}" width="${w}" height="${h}"/><text class="c" x="${x}" y="${y+5}" xml:space="preserve">${esc(s).replace(/\*\*(.+?)\*\*/g,'<tspan>$1</tspan>')}</text></g>`;

// ---- hero, wide
function heroWide(){const x=220,cx=440,back=850;
 const R=[['start',14,'Workflow(**order**=["outline", "draft", "review"],',380],
 ['outline',112,'**"outline": Script**(call=script_outline,',320],
 ['check1',174,'  gate=Gate(**check**=outline_check)),',304],
 ['draft',236,'**"draft": Step**(prompt=text("prompts/draft.md"),',320],
 ['check2',314,'  gate=Gate(**check**=draft_check,',304],
 ['judge1',368,'    **judge**=Judge(file="judges/draft.md")),',304],
 ['branch',440,'  **route**=route_draft),',250],
 ['review',526,'**"review": Step**(prompt=text("prompts/review.md"),',320],
 ['judge2',592,'  gate=Gate(**judge**=Judge(file="judges/review.md"),',304],
 ['goback',630,'    **back_targets**=["draft"],',back],
 ['you',668,'    **approval**=True)),',260]];
 const strip=s=>s.replace(/\*\*/g,'');
 return `<svg class="graph wide" viewBox="28 0 830 800" aria-hidden="true" data-graph>`+
 R.map(r=>lead(r[0],r[1],r[3],r[0]==='goback'?cx+strip(r[2]).length*8+8:cx+(strip(r[2]).match(/^ */)[0].length*8)-9)).join('')+
 edge('e0',[[x,40],[x,80]])+edge('e1',[[x,140],[x,159]])+edge('e2',[[x,189],[x,216]])+edge('e3',[[x,278],[x,299]])+edge('e4',[[x,329],[x,348]])+
 join([[x-15,314],[84,314]])+edge('loop',[[x,368],[84,368],[84,248],[120,248]])+
 edge('e5',[[x,388],[x,410]])+edge('minor',[[x,440],[42,440],[42,762],[188,762]])+edge('e6',[[x,470],[x,494]])+edge('e7',[[x,558],[x,572]])+edge('e8',[[x,612],[x,628]])+
 edge('goback',[[x,688],[back,688],[back,262],[320,262]])+edge('e9',[[x,708],[x,732]])+
 node('start',`<path class="plate" d="M60 0H380V40H60Z"/><text class="cmd" x="${x}" y="26" text-anchor="middle">tempergraph run doc-refresh</text>`)+
 box('outline',x,110,200,60,'outline','script')+check('check1',x,174)+T(x+24,180,'check','m')+
 box('draft',x,247,200,62,'draft','Claude Code',1)+check('check2',x,314)+T(x+24,320,'check','m')+judge('judge1',x,368)+T(x+28,374,'judge','m')+
 dia('branch',x,440,30)+T(x-60,430,'minor','m','middle')+T(x+22,484,'major','m')+T(x+30,428,'branch','m')+
 box('review',x,526,200,64,'review','Claude Code',1)+judge('judge2',x,592)+T(x+28,598,'judge','m')+
 stop('you',x,668,40,'asks','you')+T(300,712,'go back','m')+sheet('done',x,766,64,66,'done')+
 T(74,303,'try','m','end')+T(74,322,'again','m','end')+
 R.map(r=>code(r[0],cx,r[1],r[2],404)).join('')+
 `<text class="c" x="${cx}" y="54">units={</text><text class="c" x="${cx}" y="712">})</text></svg>`}
// ---- hero, phone
function heroPhone(){const x=92,cx=172,back=346;
 const R=[['outline',98,'**"outline": Script**(',150],['check1',156,'**check**=outline_check',106],['draft',214,'**"draft": Step**(',150],['check2',288,'**check**=draft_check',107],['judge1',342,'**judge**=Judge(...)',112],['branch',412,'**route**=route_draft',122],['review',496,'**"review": Step**(',150],['judge2',560,'**judge**=Judge(...)',112],['goback',596,'**back_targets**=["draft"]',back],['you',634,'**approval**=True',132]];
 return `<svg class="graph tall" viewBox="0 0 350 768" aria-hidden="true" data-graph>`+R.map(r=>lead(r[0],r[1],r[3],r[0]==='goback'?back-7:cx-6)).join('')+
 edge('e0',[[x,38],[x,70]])+edge('e1',[[x,126],[x,142]])+edge('e2',[[x,170],[x,196]])+edge('e3',[[x,252],[x,273]])+edge('e4',[[x,303],[x,322]])+
 join([[x-14,288],[20,288]])+edge('loop',[[x,342],[20,342],[20,224],[34,224]])+edge('e5',[[x,362],[x,384]])+
 edge('minor',[[x,412],[6,412],[6,732],[60,732]])+edge('e6',[[x,440],[x,468]])+edge('e7',[[x,524],[x,540]])+edge('e8',[[x,580],[x,596]])+
 edge('goback',[[x,654],[back,654],[back,238],[150,238]])+edge('e9',[[x,672],[x,700]])+
 node('start',`<path class="plate" d="M0 0H232V38H0Z"/><text class="cmd" x="116" y="25" text-anchor="middle">tempergraph run doc-refresh</text>`)+
 box('outline',x,98,116,56,'outline','script')+check('check1',x,156,14)+box('draft',x,224,116,56,'draft','Claude Code',1)+check('check2',x,288,14)+judge('judge1',x,342)+
 dia('branch',x,412,28)+T(12,405,'minor','m')+T(x+14,458,'major','m')+T(x+27,402,'branch','m')+box('review',x,496,116,56,'review','Claude Code',1)+judge('judge2',x,560)+
 stop('you',x,634,38,'asks','you')+T(136,674,'go back','m')+sheet('done',x,732,60,62,'done')+T(26,311,'try','m')+T(26,328,'again','m')+
 R.map(r=>code(r[0],cx,r[1],r[2],174)).join('')+`</svg>`}
const token=`<g class="token" visibility="hidden"><path class="tk" d="M-13 -17H6L13 -10V17H-13Z"/><path class="tl" d="M-7 -8H3M-7 -1H7M-7 6H7"/></g>`;
// ---- second graph, wide
function docWide(){const y=200;
 return `<svg class="graph wide" viewBox="0 0 1344 420" aria-hidden="true" data-graph>`+
 edge('e0',[[56,y],[116,y]])+edge('e1',[[230,y],[276,y]])+edge('e2',[[308,y],[354,y]])+edge('e3',[[494,y],[540,y]])+edge('e4',[[572,y],[618,y]])+
 join([[556,y-16],[556,96]])+edge('loop',[[642,y],[642,96],[425,96],[425,165]])+edge('spent',[[642,y],[642,284]])+
 edge('e5',[[666,y],[718,y]])+edge('minor',[[756,y],[756,34],[1306,34],[1306,158]])+edge('e6',[[790,y],[858,y]])+edge('e7',[[998,y],[1040,y]])+edge('e8',[[1088,y],[1130,y]])+
 edge('goback',[[1177,y],[1177,388],[425,388],[425,235]])+edge('e9',[[1222,y],[1270,y]])+token+
 node('start',sheetRaw(30,y))+T(0,y+56,'document','m')+
 box('outline',173,y,114,68,'outline','script')+check('check1',292,y,16)+T(292,y+42,'check','m','middle')+
 box('draft',425,y,140,70,'draft','Claude Code',1)+check('check2',556,y,16)+T(556,y+42,'check','m','middle')+judge('judge1',642,y,24)+T(662,y+48,'judge','m')+
 stop('spent',642,322,38,'asks','you')+T(692,328,'when the tries are spent','m')+
 dia('branch',756,y,38)+T(756,y+62,'branch','m','middle')+T(822,y-12,'major','m','middle')+T(774,60,'minor','m')+
 box('review',928,y,140,70,'review','Claude Code',1)+judge('judge2',1064,y,24)+T(1064,y+48,'judge','m','middle')+
 stop('you',1177,y,46,'asks','you')+T(880,378,'you send it back','m','middle')+sheet('done',1306,y,70,82,'done')+
 T(534,86,'problem: back with the reason','m','middle')+`</svg>`}
function sheetRaw(x,y){return `<path class="s" d="M${x-26} ${y-34}H${x+14}L${x+26} ${y-22}V${y+34}H${x-26}Z"/><path class="g thin" d="M${x-16} ${y-14}H${x+6}M${x-16} ${y-2}H${x+16}M${x-16} ${y+10}H${x+16}M${x-16} ${y+22}H${x+8}"/>`}
function docPhone(){const x=170;
 return `<svg class="graph tall" viewBox="0 0 350 892" aria-hidden="true" data-graph>`+
 edge('e0',[[x,60],[x,92]])+edge('e1',[[x,150],[x,172]])+edge('e2',[[x,200],[x,226]])+edge('e3',[[x,288],[x,316]])+edge('e4',[[x,346],[x,374]])+
 join([[x-15,331],[62,331]])+edge('loop',[[x,396],[62,396],[62,268],[106,268]])+edge('spent',[[x,396],[258,396]])+
 edge('e5',[[x,418],[x,452]])+edge('minor',[[x,484],[330,484],[330,850],[206,850]])+edge('e6',[[x,516],[x,550]])+edge('e7',[[x,610],[x,632]])+edge('e8',[[x,676],[x,700]])+
 edge('goback',[[x,742],[20,742],[20,246],[106,246]])+edge('e9',[[x,784],[x,814]])+token+
 node('start',sheetRaw(x,34))+T(x+38,40,'document','m')+
 box('outline',x,121,128,58,'outline','script')+check('check1',x,186,14)+T(x+24,191,'check','m')+
 box('draft',x,257,128,62,'draft','Claude Code',1)+check('check2',x,331,15)+T(x+24,336,'check','m')+judge('judge1',x,396,22)+T(x+18,428,'judge','m')+
 stop('spent',296,396,36,'asks','you')+T(346,350,'tries spent','m','end')+
 dia('branch',x,484,32)+T(x+52,476,'minor','m')+T(x+16,536,'major','m')+
 box('review',x,580,128,60,'review','Claude Code',1)+judge('judge2',x,654,22)+T(x+30,660,'judge','m')+
 stop('you',x,742,42,'asks','you')+T(30,732,'you send','m')+T(30,764,'it back','m')+sheet('done',x,850,68,66,'done')+
 T(70,356,'back with','m')+T(70,374,'the reason','m')+`</svg>`}
// ---- the record: eight states of the same document
const L=(y,w,c='o')=>`<path class="${c}" d="M22 ${y}H${22+w}"/>`;
const page=(o={})=>{ // o.mark headings, o.mid: old|new|new2|bad , o.all
 const mid={old:L(74,56,'old')+L(84,40,'old')+L(94,50,'old'),new:L(74,48,'nw')+L(84,60,'nw'),bad:L(74,48,'nb')+L(84,60,'nb'),new2:L(74,62,'nw')+L(84,46,'nw')+L(94,56,'nw'),ok:L(74,62,'ok')+L(84,46,'ok')+L(94,56,'ok')}[o.mid||'old'];
 return `<path class="${o.all?'pg all':'pg'}" d="M4 4H82L100 22V136H4Z"/><path class="fold" d="M82 4V22H100"/>`+
 `<g class="${o.all?'inv':''}">`+L(28,30,'h')+L(38,56)+L(48,44)+L(63,36,'h')+mid+L(109,26,'h')+L(119,54)+`</g>`+
 (o.mark?[28,63,109].map(y=>`<path class="mk" d="M11 ${y-5}V${y+5}"/>`).join(''):'')};
const sym={check:`<path class="s" d="M84 108h32v32h-32z"/><path class="g" d="M92 124l6 7l11 -14"/>`,
 agent:`<path class="s agent" d="M85 112h30l7 6v12l-7 6h-30l-7 -6v-12z"/>`,
 judge:`<circle class="s" cx="100" cy="124" r="17"/><path class="g" d="M90 124Q100 112 110 124Q100 136 90 124Z"/><circle class="gf" cx="100" cy="124" r="3"/>`,
 branch:`<path class="s" d="M100 104l20 20l-20 20l-20 -20z"/>`,you:`<path class="s agent" d="${oct(100,124,18)}"/><path class="g" d="M92 124l6 7l11 -14"/>`,none:''};
const F=[['Headings listed',{mark:1},'check','p'],['First rewrite',{mid:'new'},'agent','p'],['Judge finds a problem',{mid:'bad'},'judge','b'],['Second rewrite',{mid:'new2'},'agent','p'],['Judge passes it',{mid:'ok'},'judge','p'],['Major, so review',{mid:'ok'},'branch','p'],['You say yes',{mid:'ok'},'you','w'],['Document written',{all:1},'none','p']];
const frames=F.map((f,i)=>`<li><button type="button" data-f="${i}"><svg viewBox="0 0 124 146" aria-hidden="true"><path class="ghost" d="M4 4H82L100 22V136H4Z"/><g class="shot ${f[3]}">${page(f[1])}<g class="sy">${sym[f[2]]}</g></g></svg><span>${f[0]}</span></button></li>`).join('');

const more=require('./home.js')({esc,edge,plain,join,T,oct,node,box,check,judge,dia,stop,sheet});
const out={hero:heroWide()+heroPhone(),doc:docWide()+docPhone(),frames,...more};
const prefix=s=>s.replace(/class="([^"]*)"/g,(_,c)=>`class="${c.trim().split(/\s+/).filter(Boolean).map(x=>'l-'+x).join(' ')}"`).replace(/ class=""/g,'');
const dir=path.join(__dirname,'../../_partials');
for(const k in out)fs.writeFileSync(path.join(dir,`home-${k}.html`),prefix(out[k])+'\n');
