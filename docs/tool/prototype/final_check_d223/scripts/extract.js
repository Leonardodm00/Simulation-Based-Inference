// Extract the frame's component script and embedded data (from the BUILT .dc.html only).
const fs=require('fs');
const [,, frame, outdir] = process.argv;
const html=fs.readFileSync(frame,'utf8');
const m=html.match(/<script type="text\/x-dc" data-dc-script data-props='([^']*)'>([\s\S]*?)<\/script>/);
if(!m){console.error('no script');process.exit(1);}
fs.writeFileSync(outdir+'/script.js', m[2]);
fs.writeFileSync(outdir+'/props.json', m[1]);
const markup = html.slice(0, html.indexOf('<script type="text/x-dc"'));
fs.writeFileSync(outdir+'/markup.html', markup);
console.log('script', m[2].length, 'props', m[1]);
// links
const links=[...html.matchAll(/(?:href|src)=["']([^"']+)["']/g)].map(x=>x[1]);
console.log('links', JSON.stringify([...new Set(links)]));
const urls=[...html.matchAll(/https?:\/\/[^\s"'`)<>]+/g)].map(x=>x[0]);
console.log('urls', JSON.stringify([...new Set(urls)]));
