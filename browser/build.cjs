const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../data');
const out=path.resolve(__dirname,'../results');
fs.mkdirSync(out,{recursive:true});
const d={hash:{}};
for(const [k,file] of Object.entries({graph:'values_c1.tsv.gz',roots:'roots.tsv',incidence:'expected_incidence.tsv',changes:'expected_changes.tsv',switches:'expected_switches.tsv'})){
  const b=fs.readFileSync(path.join(root,file));
  d[k]=b.toString('base64');
  d.hash[k]=crypto.createHash('sha256').update(b).digest('hex');
}
if(d.hash.graph!=='f368c7d78c5d8157c0895a8eca679285314ea08e80bd4a9e1111f8d9e1c9b70f')throw Error('graph');
if(d.hash.roots!=='a742969423b09d741cb6421e9ffd6eda4c7c878f0272d14817ff339bac26bf94')throw Error('roots');
const text=f=>fs.readFileSync(path.join(__dirname,f),'utf8');
const escape=x=>x.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
{
  const output=text('layout.html').replace('__DATA__',()=>JSON.stringify(d)).replace('__COMPUTE__',()=>text('compute.js')).replace('__LICENSE__',()=>escape(fs.readFileSync(path.join(root,'LICENSE-mathlib.txt'),'utf8')));
  fs.writeFileSync(path.join(out,'ProofReuse.html'),output);
}
const recalc=require('./compute.js');
recalc(d,(n,s)=>console.log(n,s)).then(async x=>{
 console.table(x.totals);console.table(x.flips);
 await require('node:assert').rejects(recalc({...d,graph:'AA=='},()=>{}),/SHA-256/);
 console.log('Tampered graph rejected.');
}).catch(e=>{console.error(e);process.exitCode=1});
