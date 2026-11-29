// Builder: for each purpose x layer, fire every rendered event (fresh component each) and record which change the model (hp) or the search space (sp).
const H=require('./harness.js'); const fr=H.loadFrame('Builder'); fr.needsThree=true;
const L=['guided','standard','expert','author'];
function snap(c){ const s=c.state||{}; return JSON.stringify({hp:c._hp(), sp:s.sp||null}); }
const res={};
for (const P of ['loaded','setup']) for (const lay of L) {
  const c0=H.makeComponent(fr,{purpose:P,layer:lay}); let v=c0.renderVals();
  // open all sections first so their controls render
  (v.sections||[]).forEach(s=>{ if(!s.open && s.toggle) s.toggle(); }); v=c0.renderVals(); let R=H.render(fr.tree,v);
  const baseState=JSON.parse(JSON.stringify(c0.state||{}));
  const n=R.events.length; const editing=new Set(); let inputs=R.inputs.filter(e=>!(e.attrs.disabled===true||e.attrs.disabled==='true'||e.attrs.readonly)).length;
  for (let i=0;i<n;i++){
    const c=H.makeComponent(fr,{purpose:P,layer:lay}); c.state=JSON.parse(JSON.stringify(baseState)); let v2=c.renderVals(); const R2=H.render(fr.tree,v2); const e=R2.events[i]; if(!e||typeof e.fn!=='function') continue;
    const b=snap(c);
    for (const val of ['0','1','0.5','3','999']) { const ev=H.fakeEvent(e.el); ev.target.value=val; ev.target.checked=true; try{ e.fn(ev);}catch(x){} }
    if (snap(c)!==b) editing.add((e.raw+' '+(e.el.attrs['data-tour']||'')+' '+(e.el.text||e.el.attrs['aria-label']||'')).slice(0,90));
  }
  res[P+'/'+lay]={events:n, enabledInputs:inputs, editingEvents:[...editing]};
}
for (const k in res) { console.log(k,'events',res[k].events,'enabled inputs',res[k].enabledInputs,'events that change hp/sp:',res[k].editingEvents.length); if(k.startsWith('loaded')) res[k].editingEvents.slice(0,15).forEach(x=>console.log('    ',x)); }
require('fs').writeFileSync('out_builder_purpose.json',JSON.stringify(res,null,1));
