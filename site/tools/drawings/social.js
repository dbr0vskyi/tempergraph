// The picture a link to the site shows: node site/tools/drawings/social.js
// Writes assets/social-preview.png (1280 by 640) from the site's own styles. Needs Playwright with Chromium.
const fs=require('fs'),path=require('path');
const {chromium}=require('playwright');
const {edge,T,box,check,judge,dia,stop,sheet,prefix}=require('./parts.js');
const root=path.join(__dirname,'../../..'),page=path.join(root,'site/.social-preview.html');
const at=(state,s)=>s.replace(/<g class="(n|e)"/,`<g class="$1 on" data-st="${state}"`);
const x=150;
const graph=
 at('pass',edge('',[[x,72],[x,108]]))+at('back',edge('',[[x-28,270],[44,270],[44,36],[x-84,36]]))+
 edge('',[[x,302],[x,336]])+edge('',[[x+36,374],[312,374]])+edge('',[[x,412],[x,448]])+edge('',[[x+50,494],[362,494],[362,426]])+
 at('pass',box('',x,36,164,72,'draft','Claude Code',1))+at('pass',check('',x,126,18))+at('pass',edge('',[[x,144],[x,240]]))+
 at('back',judge('',x,270,30))+dia('',x,374,36)+stop('',x,494,48,'asks','you')+sheet('',362,374,96,100)+T(362,382,'done','b','middle')+
 T(x+32,132,'a script checks it','m')+T(x+44,276,'a second AI judges it','m')+T(34,160,'try','m','end')+T(34,182,'again','m','end');
const html=`<!doctype html><html lang="en"><meta charset="utf-8"><link rel="stylesheet" href="assets/site.css"><link rel="stylesheet" href="assets/line.css">
<style>html,body{margin:0}body{width:1280px;height:640px;overflow:hidden;background:var(--bg);color:var(--ink)}
.brand{position:absolute;left:64px;top:52px;display:flex;align-items:center;gap:16px;font-weight:700;font-size:36px}
h1{position:absolute;left:64px;top:176px;margin:0;font-size:78px;line-height:1.04;font-weight:700;letter-spacing:-.01em;max-width:none}
p{position:absolute;left:64px;top:470px;margin:0;font-size:31px;line-height:1.35}
.l-on .l-run{visibility:visible;stroke-dasharray:none}
svg.l-graph{position:absolute;left:780px;top:44px;width:470px;height:552px;overflow:visible}
.l-graph .l-b{font-size:25px!important}.l-graph .l-m{font-size:21px!important}</style>
<body class="line"><div class="brand"><img src="../assets/logo.svg" width="60" height="60" alt="">tempergraph</div>
<h1>An open-source<br>workflow engine<br>for AI agents</h1><p>It checks each result, then goes on,<br>goes back or asks you.</p>
<svg class="l-graph" viewBox="-10 0 470 552">${prefix(graph)}</svg></body></html>`;
(async()=>{fs.writeFileSync(page,html);const b=await chromium.launch();
 try{const p=await b.newPage({viewport:{width:1280,height:640},colorScheme:'light'});await p.goto('file://'+page);await p.evaluate(()=>document.fonts.ready);
  await p.screenshot({path:path.join(root,'assets/social-preview.png')})}
 finally{await b.close();fs.unlinkSync(page)}})();
