// The README's picture of a run, light and dark: node site/tools/drawings/readme.js
// Writes assets/how-it-works-{light,dark}.svg. It shows what specs `compiler-and-flow`, `judge-and-verdict`,
// `gate-and-human`, `budgets-and-failures` and `run-outcome` state: change it in step with them, and the
// picture's alt text in README.md with it. GitHub loads no fonts for it, so the boxes leave room for a wider one.
const fs=require('fs'),path=require('path');
const {join:line,T,box,check,judge,stop,sheet,prefix}=require('./parts.js');
const dash=pts=>`<g class="dash">${line(pts)}</g>`;
const y=176,low=372;
const drawing=
 line([[118,y],[150,y]])+line([[290,y],[322,y]])+line([[362,y],[404,y]])+line([[456,y],[498,y]])+line([[638,y],[682,y]])+line([[846,y],[896,y]])+
 line([[568,y-36],[568,92],[244,92],[244,y-36]])+T(406,82,'next step, try again, or an earlier step','m','middle')+
 line([[764,y-36],[764,36],[196,36],[196,y-36]])+T(480,26,'a criterion of the whole result isn’t met','m','middle')+
 line([[342,y+20],[342,268],[532,268],[532,y+36]])+T(437,259,'failed: no judge','m','middle')+
 line([[592,y+36],[592,low-46]])+T(606,268,'the judge can’t tell, step','m')+T(606,288,'blocked, tries spent,','m')+T(606,308,'or your approval','m')+
 line([[546,low],[220,low],[220,y+36]])+T(383,low-10,'go on, try again, go back','m','middle')+T(383,low+24,'or stop the run','m','middle')+
 line([[800,y+36],[800,low],[638,low]])+T(719,low+24,'your sign-off','m','middle')+
 dash([[944,y+38],[944,low-36]])+T(934,268,'record','m','end')+
 sheet('',62,y,114,80)+T(62,y-2,'good','b','middle')+T(62,y+20,'outcome','b','middle')+
 box('',220,y,140,72,'step','agent or script',1)+check('',342,y,20)+T(342,y-32,'check','m','middle')+judge('',430,y,26)+T(430,y-38,'judge','m','middle')+
 box('',568,y,140,72,'gate','a rule decides')+box('',764,y,164,72,'outcome gate','the whole result')+sheet('',944,y,92,76)+T(944,y+7,'done','b','middle')+
 stop('',592,low,46,'asks','you')+box('',930,low,136,72,'review','finds causes',1);
for(const [name,ink,fill] of [['light','#14181a','#ffffff'],['dark','#eef0f1','#161b22']]){
 const css=`.l-base,.l-g{fill:none;stroke:${ink}}.l-base{stroke-width:2.2}.l-g{stroke-width:2.4}.l-s{fill:${fill};stroke:${ink};stroke-width:2}.l-agent{stroke-width:3.6}.l-thin{stroke-width:2}.l-gf,.l-tip{fill:${ink}}.l-dash .l-base{stroke-dasharray:6 5}text{fill:${ink};font-family:"D-DIN","DIN Alternate",Bahnschrift,"Helvetica Neue",Arial,sans-serif}.l-b{font-size:20px;font-weight:700}.l-m{font-size:16.5px}`;
 fs.writeFileSync(path.join(__dirname,`../../../assets/how-it-works-${name}.svg`),`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1010 430" width="1010" height="430">\n<style>${css}</style>\n${prefix(drawing).replace(/ data-n=""/g,'')}\n</svg>\n`);
}
