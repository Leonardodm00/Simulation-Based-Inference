const fs = require('fs');
function recorder(name) { const out = []; return {
  ok(cond, what, evidence) { out.push({ pass: !!cond, what, evidence: cond ? undefined : evidence }); if (!cond) console.log('FAIL', what, typeof evidence === 'string' ? evidence.slice(0, 400) : String(JSON.stringify(evidence)).slice(0, 400)); },
  info(what, v) { out.push({ info: true, what, v }); console.log('INFO', what, typeof v === 'string' ? v.slice(0, 300) : String(JSON.stringify(v)).slice(0, 300)); },
  done() { const p = out.filter(x => x.pass === true).length, f = out.filter(x => x.pass === false).length; console.log(`SUMMARY ${name}: ${p} passed, ${f} failed`); fs.writeFileSync(__dirname + '/out_' + name + '.json', JSON.stringify(out, null, 1)); } }; }
module.exports = { recorder };
