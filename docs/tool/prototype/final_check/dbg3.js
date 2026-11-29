const H=require('./harness.js'); const fr=H.loadFrame(process.argv[2]);
const c=H.makeComponent(fr,{layer:'standard'}); let v=c.renderVals(); if(v.skip) v.skip(H.fakeEvent());
c.setState({ex:'electrodes_per_subset', info:'electrodes_per_subset', sel:'electrodes_per_subset'}); v=c.renderVals();
const R=H.render(fr.tree,v); R.texts.filter(x=>/n_\{e\}|σ_\{sm\}/.test(x.t)).forEach(x=>console.log(x.attr||'text', '|', x.anc.slice(-3).join('>'), '|', x.t.slice(0,80)));
