const fs=require('fs'); const H=require('./harness.js');
const E=JSON.parse(fs.readFileSync('/home/claude/work/proto/texts/explain.json'));
const IDS=JSON.parse(fs.readFileSync('/home/claude/work/proto/shared/explain_ids.json'));
const all=[].concat(...Object.values(IDS.groups));
const ex=require('/home/claude/work/proto/shared/explain_rt.js');
const want={guided:['What it does'],standard:['What it does','Works together with','What it changes','Typical values'],expert:['What it does','Works together with','What it changes','Typical values','In formulas','Range in the code','Where the code reads it']};
want.author=want.expert.concat(['In the bundle','Must match']);
let miss=[],short=[]; 
all.forEach(id=>{ ['guided','standard','expert','author'].forEach(L=>{ const r=ex(E,id,L); if(!r.found) miss.push(id+'@'+L); else { const lab=r.sections.map(s=>s.label); const m=want[L].filter(x=>!lab.includes(x)); if(m.length) short.push(id+'@'+L+' lacks '+m.join('/')); } }); });
const extra=Object.keys(E.params).filter(k=>!all.includes(k));
console.log('ids',all.length,'db params',Object.keys(E.params).length,'missing',miss.length,miss.slice(0,20),'\nshort',short.length,short.slice(0,30),'\nextra in db',extra);
// frames' inlined DB equal to explain.json?
for (const f of ['Main','Builder','Arms','Preprocess','Inspect']) {
  const fr=H.loadFrame(f); fr.needsThree=f==='Builder'; global.__EX=[];
  const c=H.makeComponent(fr,{}); try{ c.renderVals(); }catch(e){}
  // call explainFor directly through a known id: find DB by forcing call
  let DB=null;
  try { const fn=new Function('DCLogic', fr.code.replace('class Component','var __probe = function(){ return typeof DB!=="undefined"?DB:null };\nclass Component')+'\nreturn Component;'); } catch(e){}
  // search code for the JSON of params: compare by text of one long field
  const sample=E.params.lr.expert.math; const inl=fr.code.includes(JSON.stringify(sample).slice(1,-1));
  const allFields=[]; Object.entries(E.params).forEach(([k,p])=>{ allFields.push(p.guided); });
  const missingFields=allFields.filter(t=>!fr.code.includes(JSON.stringify(t).slice(1,-1))).length;
  console.log(f,'inlined lr.math',inl,'guided texts not found verbatim in logic:',missingFields,'of',allFields.length);
}
