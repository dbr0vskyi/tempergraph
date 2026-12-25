// The parts every line drawing of the site is made of: box = script, cut corners = agent, circle = judge,
// diamond = branch, octagon = a stop for you, sheet = something written. Styled by site/assets/line.css (prefix l-).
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
const prefix=s=>s.replace(/class="([^"]*)"/g,(_,c)=>`class="${c.trim().split(/\s+/).filter(Boolean).map(x=>'l-'+x).join(' ')}"`).replace(/ class=""/g,'');
module.exports={esc,edge,plain,join,T,oct,node,box,check,judge,dia,stop,sheet,lead,code,prefix};
