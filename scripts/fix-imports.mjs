// Rewrites extensionless relative ES-module specifiers in the xash3d-fwgs npm dist so it loads natively in browsers.
import fs from 'node:fs'; import path from 'node:path';
const root = process.argv[2];
const walk = d => fs.readdirSync(d,{withFileTypes:true}).flatMap(e => e.isDirectory()?walk(path.join(d,e.name)):[path.join(d,e.name)]);
const re = /(\bfrom\s*|\bimport\s*\(?\s*)(["'])(\.{1,2}\/[^"']*)\2/g;
for (const f of walk(root).filter(f=>f.endsWith('.js') && !f.endsWith('raw.js'))) {
  const dir = path.dirname(f); let s = fs.readFileSync(f,'utf8');
  const out = s.replace(re,(m,pre,q,spec)=>{
    if (/\.(m?js|wasm|json)$/.test(spec)) return m;
    const abs = path.resolve(dir,spec);
    let r = fs.existsSync(abs+'.js') ? spec+'.js' : (fs.existsSync(path.join(abs,'index.js')) ? spec.replace(/\/?$/,'/')+'index.js' : spec);
    return pre+q+r+q;
  });
  if (out!==s) { fs.writeFileSync(f,out); console.log('patched',path.relative(root,f)); }
}
