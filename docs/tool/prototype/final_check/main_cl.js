const H=require('./harness.js'); const fr=H.loadFrame('Main'); const fs=require('fs');
function grab(setup){ const c=H.makeComponent(fr,{layer:'expert'}); let v=c.renderVals(); v.skip(H.fakeEvent()); setup(c); v=c.renderVals();
  const out=[]; const seen=new Set(); (function w(o,p){ if(o==null) return; if(typeof o==='string'){ if(/^\s*\{/.test(o)&&o.includes('"resources"')) out.push([p,o]); return;} if(typeof o!=='object'||seen.has(o)) return; seen.add(o); for(const k of Object.keys(o)) w(o[k],p+'.'+k); })(v,'v'); return {c,out}; }
// illustrative
let r=grab(c=>{}); console.log('illustrative blocks', r.out.map(x=>x[0]));
fs.writeFileSync('main_cl_illus.json', r.out.length? r.out[0][1]:'{}');
// synthetic: use the tour's setup action for the cluster tour
const toursSrc=JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/main.tours.json','utf8'));
const tc=toursSrc.tours.find(t=>/cluster/i.test(t.id)); console.log('cluster tour', tc.id, tc.steps[0].action);
r=grab(c=>{ c._tourStart(tc.id); const v=c.renderVals(); v.tcDo(H.fakeEvent()); });
console.log('synth blocks', r.out.map(x=>x[0]), 'src', (r.c.state||{}).src, Object.keys(r.c.state||{}).join(','));
fs.writeFileSync('main_cl_synth.json', r.out.length? r.out[0][1]:'{}');
