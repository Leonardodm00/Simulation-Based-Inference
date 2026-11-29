const H=require('./harness.js'); const fr=H.loadFrame('Main');
for (const L of ['standard','expert']) { const c=H.makeComponent(fr,{layer:L}); let v=c.renderVals(); v.skip(H.fakeEvent());
c._tourStart('runcluster'); v=c.renderVals(); v.tcDo(H.fakeEvent()); c.setState({tour:null, route:'cluster'});
v=c.renderVals(); v.clStages.forEach(q=>console.log(L,q.tour,'|',q.desc,'|',q.cmd));
const R=H.render(fr.tree,v); R.texts.filter(x=>/sbitool run|sbitool\.run|proposed/i.test(x.t)).forEach(x=>console.log('  TEXT',x.t.slice(0,300)));
v.clFolders.forEach(f=>console.log('  folder',JSON.stringify(f).slice(0,250)));
}
