const H=require('./harness.js'); const fr=H.loadFrame('Inspect');
const c=H.makeComponent(fr,{layer:'standard'}); let v=c.renderVals(); let R=H.render(fr.tree,v);
const words=(R)=>R.texts.filter(x=>!x.attr && x.t.split(/\s+/).length>=6);
console.log('6+ word texts (expl off):', words(R).map(x=>x.anc.slice(-1)+'|'+x.t.slice(0,90)).slice(0,30).join('\n  '));
console.log('panel keys:', Object.keys(v).filter(k=>/open|hide|show|left|right|handle|pause|motion|wait|spin|busy|saved|origin|recompute|from/i.test(k)).map(k=>k+'='+(typeof v[k]==='function'?'fn':JSON.stringify(v[k]).slice(0,50))).join('\n  '));
