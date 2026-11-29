const H=require('./harness.js'); const fr=H.loadFrame('Inspect');
for (const L of ['guided','expert']) {
const c=H.makeComponent(fr,{layer:L}); let v=c.renderVals(); let R=H.render(fr.tree,v);
console.log('== layer',L,'explanation flag keys:', Object.keys(v).filter(k=>/expl|exOn|explain/i.test(k)).map(k=>k+'='+(typeof v[k]==='function'?'fn':JSON.stringify(v[k]).slice(0,40))).join(' '));
const long=R.texts.filter(x=>!x.attr && x.t.split(/\s+/).length>=9 && !x.anc.some(a=>/tour|coach|tutorial/i.test(a)));
console.log(' long visible texts with Explanations at default:', long.length); long.slice(0,25).forEach(x=>console.log('   ',x.anc.slice(-2).join('>'),'|',x.t.slice(0,160)));
}
