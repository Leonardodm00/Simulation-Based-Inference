const H=require('./harness.js'); const fr=H.loadFrame('Inspect'); const fs=require('fs');
const c=H.makeComponent(fr,{}); c.renderVals(); const C=c._core(); const recs=c._recs();
const out=[];
for (let r=0;r<Math.min(3,recs.length);r++){ const it=recs[r]; const R=C.read(it);
  if(!R){ console.log('keys of core', Object.keys(C).join(' ')); break; }
  const T=it.n_samples/C.FS; const spans=[[0,T],[T*0.2,T*0.7],[1.0,3.5]];
  spans.forEach(sp=>{ out.push({rec:r, span:sp, times: Object.fromEntries(R.ids.map(e=>[e, R.times[e]])), stats: C.statistics(R, sp[0], sp[1]), T}); }); }
fs.writeFileSync('insp_stats.json', JSON.stringify(out)); console.log('cases', out.length);
