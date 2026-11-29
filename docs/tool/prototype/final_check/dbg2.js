const H=require('./harness.js'); const fs=require('fs');
const [,,name,tf,tid,si,lay,needle]=process.argv;
const fr=H.loadFrame(name); fr.needsThree= name==='Builder';
const T=JSON.parse(fs.readFileSync(tf,'utf8'));
const c=H.makeComponent(fr,{layer:lay}); let v=c.renderVals();
if(v.skip) v.skip(H.fakeEvent());
if(name==='Main') c._tourStart(tid); else c.setState({tour:{id:tid,i:+si, at: c._tourSnap? c._tourSnap():undefined}});
v=c.renderVals(); const R=H.render(fr.tree,v);
const i=R.texts.findIndex(x=>x.t.includes(needle)); console.log(R.texts.slice(i,i+25).map(x=>JSON.stringify(x.t)).join(' | '));
