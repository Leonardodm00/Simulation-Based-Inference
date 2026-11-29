const H=require('./harness.js'); const name=process.argv[2]; const props=JSON.parse(process.argv[3]||'{}');
const fr=H.loadFrame(name); fr.needsThree=name==='Builder';
const c=H.makeComponent(fr,props); let v=c.renderVals(); if(v.skip) v.skip(H.fakeEvent());
if (process.argv[4]) eval(process.argv[4]);
v=c.renderVals(); const R=H.render(fr.tree,v);
const seq=R.texts.filter(x=>!x.attr).map(x=>x.t.trim());
console.log(seq.join(' | ').slice(0, +(process.env.N||6000)));
