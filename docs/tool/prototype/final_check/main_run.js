const H=require('./harness.js'); const fr=H.loadFrame('Main');
const c=H.makeComponent(fr,{layer:'standard'}); let v=c.renderVals(); v.skip(H.fakeEvent());
c._tourStart('runlocal'); v=c.renderVals(); v.tcDo(H.fakeEvent()); c.setState({tour:null});
const st=()=>{ const v=c.renderVals(); return v.rsItems.map(q=>q.tour+':'+Object.keys(q).filter(k=>typeof q[k]!=='function'&&!/^(tour|pid|ex)/.test(k)).map(k=>k+'='+String(q[k]).slice(0,30)).join(',')).join('\n  '); };
console.log('state', c.state.route, c.state.stage); console.log('  '+st());
for (const k of ['full','dry','smoke']) { const it=c.renderVals().rsItems.find(q=>q.tour==='rs-'+k); it.start(); console.log('after start',k,'rsRun=',JSON.stringify(c.state.rsRun),'done=',JSON.stringify(c.state.rsDone)); }
for (let i=0;i<200 && c.state.rsRun;i++) H.flush(0,3);
console.log('after timers', JSON.stringify(c.state.rsDone), JSON.stringify(c.state.rsRun));
for (const k of ['full','dry']) { const it=c.renderVals().rsItems.find(q=>q.tour==='rs-'+k); it.start(); console.log('after start',k,'rsRun=',JSON.stringify(c.state.rsRun)); for (let i=0;i<300 && c.state.rsRun;i++) H.flush(0,3); console.log(' done', JSON.stringify(c.state.rsDone)); }
console.log('  '+st());
// cluster: marks
c.setState({route:'cluster'}); let cs=c.renderVals().clStages; console.log('cluster stages', cs.map(q=>q.tour+':'+Object.keys(q).filter(k=>typeof q[k]!=='function').map(k=>k+'='+String(q[k]).slice(0,25)).join(',')).join('\n '));
for (const k of ['full','dry','smoke','full','dry','full']) { const it=c.renderVals().clStages.find(q=>q.tour==='cs-'+k); it.mark2(); console.log('mark',k,'->',JSON.stringify(c.state.clDone)); }
