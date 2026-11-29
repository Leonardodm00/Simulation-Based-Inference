const H=require('./harness.js'); const fr=H.loadFrame('Main'); const fs=require('fs');
const T=JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/main.tours.json','utf8'));
const out=[];
for (const syn of [true,false]) {
  const c=H.makeComponent(fr,{layer:'expert'}); let v=c.renderVals(); v.skip(H.fakeEvent());
  if (syn) { c._tourStart('runcluster'); v=c.renderVals(); v.tcDo(H.fakeEvent()); c.setState({tour:null}); }
  else { c.setState({route:'cluster', stage:'run'}); }
  v=c.renderVals(); if(!out.length) console.log('keys with prob/rule:', Object.keys(v).filter(k=>/prob|rule|bad|cl[A-Z]/i.test(k)).join(' '));
  for (const mc of [8,10,12,13,16,20,24]) for (const drv of [1,4,8]) for (const tn of [4,8,16]) for (const bfn of [4,8,20]) {
    c.setState({cl: Object.assign({}, (c.state.cl||{}), {max_cores:mc, driver:drv, tn:tn, bfn:bfn})});
    v=c.renderVals(); const J=JSON.parse(v.clJson);
    out.push({syn, mc,drv,tn,bfn, probs: v.clProbs!==undefined? v.clProbs : (v.clRule||null), json:J});
  }
}
fs.writeFileSync('main_grid.json', JSON.stringify(out));
console.log(out.length, JSON.stringify(out[5].probs).slice(0,300));
