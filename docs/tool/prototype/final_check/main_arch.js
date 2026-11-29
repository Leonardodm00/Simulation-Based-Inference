const H=require('./harness.js'); const fr=H.loadFrame('Main'); const fs=require('fs');
const T=JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/main.tours.json','utf8'));
for (const L of ['guided','standard','expert','author']) {
const c=H.makeComponent(fr,{layer:L}); let v=c.renderVals(); v.skip(H.fakeEvent());
c._tourStart('arch'); v=c.renderVals(); v.tcDo(H.fakeEvent()); c.setState({tour:null, layer:L});
v=c.renderVals(); let R=H.render(fr.tree,v);
const archEls=R.inputs.filter(e=>e.anc.some(a=>/arch/.test(a)));
const archEvents=R.events.filter(e=>e.el.anc.some(a=>/#arch/.test(a)));
console.log(L,'stage',c.state.stage,'inputs in arch',archEls.length, archEls.map(e=>e.attrs.type+':'+(e.attrs['aria-label']||'')).join(','), '\n  events in arch', [...new Set(archEvents.map(e=>e.raw+'('+(e.el.text||e.el.attrs['aria-label']||'').slice(0,30)+')'))].join(' '));
const before=JSON.stringify({hp:c.state.hp, loaded:c.state.loaded, model:c.state.model});
archEvents.forEach(e=>{ try{ const ev=H.fakeEvent(e.el); ev.target.value='3'; e.fn(ev);}catch(x){} });
console.log('  links', R.links.join(' '), ' state keys changed?', before!==JSON.stringify({hp:c.state.hp, loaded:c.state.loaded, model:c.state.model}));
const hp = R.texts.filter(x=>x.anc.some(a=>/arch-hp/.test(a))).map(x=>x.t); console.log('  arch-hp texts:', hp.slice(0,60).join(' | ').slice(0,1500));
}
