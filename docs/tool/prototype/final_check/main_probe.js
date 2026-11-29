const H=require('./harness.js'); const fr=H.loadFrame('Main');
const c=H.makeComponent(fr,{}); let v=c.renderVals(); let R=H.render(fr.tree,v);
console.log('SPLASH texts:', JSON.stringify(R.texts.map(x=>x.t)), 'events', R.events.map(e=>e.raw), 'inputs', R.inputs.length, 'tours', [...R.tours]);
v.skip(H.fakeEvent()); v=c.renderVals(); R=H.render(fr.tree,v);
console.log('APP keys:', Object.keys(v).length);
console.log('stage-ish keys', Object.keys(v).filter(k=>/stage|step|go|idx|arch|route|run|load|folder/i.test(k)).join(' '));
console.log('tours rendered', [...R.tours].join(' '));
console.log(R.texts.slice(0,120).map(x=>x.t).join(' | ').slice(0,4000));
