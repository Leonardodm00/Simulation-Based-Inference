const H=require('./harness.js'); const fr=H.loadFrame('Inspect');
let now=1.7e12, Q=[], RQ=[];
const c=H.makeComponent(fr,{layer:'standard'});
c._hostExtra={ now:()=>now, setTimeout:(f,ms)=>{Q.push(f);return Q.length;}, clearTimeout:()=>{}, raf:(f)=>{RQ.push(f);return RQ.length;}, caf:()=>{}, reduced:false };
let v=c.renderVals(); ['setProbe','setTraces','setHist','setRoot'].forEach(k=>{ try{ v[k](H.mkEl('canvas',800,500)); }catch(e){} });
if (c.componentDidMount) c.componentDidMount();
const run=(ms)=>{ for(let t=0;t<ms;t+=30){ now+=30; const q=Q; Q=[]; q.forEach(f=>f()); const r=RQ; RQ=[]; r.forEach(f=>f(now)); } };
const show=(tag)=>{ v=c.renderVals(); const R=H.render(fr.tree,v); const o=R.texts.filter(x=>/computed now|read from the saved|computing|saved/.test(x.t)).map(x=>x.t); console.log(tag,'| probeBusy',v.probeBusy, JSON.stringify(v.probeWaitText),'| tableBusy',v.tableBusy,'| origin:',JSON.stringify([...new Set(o)]).slice(0,300),'| canRecompute',v.canRecompute); return R; };
show('t0'); run(60); show('t+60ms');
run(20000); show('after 20 s');
// open another recording then go back
const items=()=>{ let found=null; (function w(o,d){ if(!o||typeof o!=='object'||d>3||found) return; if(Array.isArray(o)&&o.length&&o[0]&&o[0].kind&&o[0].pick) { found=o; return;} Object.values(o).forEach(x=>w(x,d+1)); })(c.renderVals(),0); return found; };
let it=items(); it[1].pick(); show('picked rec 2'); run(100); 
it=items(); it[2].pick(); show('picked rec 3 before rec 2 finished (newer replaces older)'); const J=Object.keys(c._jobs()).map(k=>k+':'+c._jobs()[k].label); console.log('   jobs', J);
run(30000); show('after 30 s');
it=items(); it[0].pick(); show('back to rec 1 (seen before)');
v=c.renderVals(); if (v.canRecompute) { v.recompute(); show('recompute pressed'); run(30000); show('after recompute'); }
// pause: count RAF scheduling while paused
v=c.renderVals(); v.togglePause(); RQ=[]; run(3000); console.log('paused: state.paused', c.state.paused, 'raf callbacks queued during 3 s of pause:', RQ.length);
// panels
v=c.renderVals(); v.hideLeft(); v.hideRight(); v=c.renderVals(); console.log('panels hidden', v.leftOpen, v.rightOpen, 'show handles', v.leftClosed, v.rightClosed); v.showLeft(); v.showRight(); v=c.renderVals(); console.log('panels shown', v.leftOpen, v.rightOpen);
// pause during a computation
v=c.renderVals(); it=items(); it[3].pick(); RQ=[]; run(200); console.log('computing, not paused? paused=',c.state.paused,' raf queued:', RQ.length, 'busy', c.renderVals().probeBusy);
