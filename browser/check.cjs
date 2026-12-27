const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const html=fs.readFileSync(path.join(__dirname,'../results/ProofReuse.html'),'utf8');
const elements={};
for(const [,id] of html.matchAll(/ id="(\w+)"/g))elements[id]={classList:{add(){},remove(){}}};
elements.fixture.textContent=html.match(/<script id="fixture" type="application\/json">(.+?)<\/script>/s)[1];
const script=html.match(/<script>\s*(.+?)<\/script>/s)[1].replace(/run\(\);\s*$/,'return run();');
const document={getElementById:id=>elements[id]};
(async()=>{
 await Function('document',script)(document);
 for(let i=0;i<2;i++){
  if(i)await elements.again.onclick();
  console.log(elements.status.textContent);
  assert.equal(elements.progress.value,100);
  assert.equal(elements.results.hidden,false);
  for(const [id,n] of Object.entries({table:6,flips:3,changes:22}))
   assert.equal(elements[id].innerHTML.split('<tr').length,n+1);
  assert.match(elements.takeaway.textContent,/18、2、2/);
 }
})().catch(e=>{console.error(e);process.exitCode=1});
