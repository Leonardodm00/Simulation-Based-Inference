const H=require('./harness.js'); const fr=H.loadFrame('Builder'); fr.needsThree=true;
const c=H.makeComponent(fr,{}); const v=c.renderVals();
console.log(Object.keys(v).filter(k=>/^hud/.test(k)).map(k=>k+'='+v[k]).join('\n')); console.log(JSON.stringify(c._hp()));
const R=H.render(fr.tree,v); const i=R.texts.findIndex(x=>/Length through/.test(x.t)); console.log(R.texts.slice(Math.max(0,i-30),i+6).map(x=>x.t).join(' | '));
