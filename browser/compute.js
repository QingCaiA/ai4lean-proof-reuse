async function reproduce(d,progress) {
  "use strict";
  const assert=(ok,why)=>{if (!ok) throw new Error(why)};
  const bytes=key=>Uint8Array.from(atob(d[key]), c=>c.charCodeAt(0));
  const decode=b=>new TextDecoder('utf-8',{fatal:true}).decode(b);
  function table(key) {
    const [fields,...lines]=decode(bytes(key)).trimEnd().split(/\r?\n/);
    const cols=fields.split('\t');
    return lines.map(line=>{
      const cells=line.split('\t');
      assert(cells.length===cols.length,key+' 列数异常');
      return Object.fromEntries(cols.map((f,i)=>[f,cells[i]]));
    });
  }
  progress(3,'核对输入指纹');
  assert(globalThis.crypto?.subtle && globalThis.DecompressionStream,'请用近期版本的 Chrome、Edge 或 Firefox 在本机打开文件。');
  for (const [k,expect] of Object.entries(d.hash)) {
    const hash=await crypto.subtle.digest('SHA-256',bytes(k));
    const actual=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('');
    assert(actual===expect,k+' 的 SHA-256 不匹配');
  }
  const roots=table('roots'), lens=roots.map(r=>Number(r.targets));
  const fixed=lens.filter(x=>x>0).length, focus=roots.filter(r=>r.side!=='other').length;
  assert(roots.length===87 && fixed===65 && focus===12,'样本量异常');
  progress(10,'解压两份依赖图');
  const stream=new Blob([bytes('graph')]).stream().pipeThrough(new DecompressionStream('gzip'));
  const raw=decode(await new Response(stream).arrayBuffer());
  const lines=raw.trimEnd().split(/\r?\n/);
  function graph(side) {
    const index=new Map(), rows=[];
    for (const line of lines) {
      if(!line.startsWith(side+'\t'))continue;
      const [,name,owner,kind,count,...refs]=line.split('\t');
      if (!index.has(name)) {
        index.set(name,rows.length);
        rows.push({name,owner,kind,v:new Set(),t:new Set()});
      }
      const node=rows[index.get(name)];
      if(owner!==node.owner)node.owner=null;
      assert(node.kind===kind && +count<=refs.length,'节点类型或边数异常');
      refs.forEach((r,i)=>(i<+count?node.v:node.t).add(r));
    }
    const id=name=>{assert(index.has(name),'引用缺失 '+name);return index.get(name)};
    for(const n of rows) {
      n.external=n.kind==='thmInfo' && n.owner && n.owner!=='Mathlib.Analysis.Normed.Lp.ProdLp';
      n.V=Array.from(n.v,id);
      n.E=Array.from(new Set([...n.v,...n.t]),id);
      n.T=n.kind==='thmInfo'?n.V.filter(i=>rows[i].kind==='thmInfo'):[];
    }
    function walk(root,mode) {
      const seen=new Uint8Array(rows.length), start=id(root), queue=[start];
      const name=new Set(),file=new Set();
      seen[start]=1;
      for(let i=0;i<queue.length;i++) {
        const n=rows[queue[i]];
        if(n.external){name.add(n.name);file.add(n.owner)}
        for(const j of n[mode]) if(!seen[j]){queue.push(j);seen[j]=1}
      }
      return {name,file};
    }
    return walk;
  }
  const orig=graph('actual'),split=graph('split');
  const totals=[],changes=[],flips=[];
  for (const [step,mode] of ['T','V','E'].entries()) {
    await progress(24+24*step,'逐根遍历并比较所有查询对 · '+mode);
    const lookups=roots.map(({root},i)=>{
      const pair=[orig(root,mode),split(root,mode)];
      for(const row of pair) {
        if(mode==='T')assert(row.file.size===lens[i],'根清单不一致 '+root);
        else assert(row.name.size>0,'宽图存在空根');
      }
      return pair;
    });
    for(const unit of ['name','file']) {
      const scores=new Map();
      let before12=0,after12=0,loss12=0,gain12=0,changed12=0,changed87=0,before65=0,after65=0;
      for(const [i,pair] of lookups.entries()) {
        const {root,side}=roots[i], inFocus=side!=='other';
        const a=pair[0][unit],b=pair[1][unit];
        if(inFocus){before12+=a.size;after12+=b.size}
        if(lens[i]>0){before65+=a.size;after65+=b.size}
        let changed=false;
        for(const [from,to,k] of [[a,b,0],[b,a,1]]) {
          for(const item of from) {
            if(lens[i]>0) {
              if(!scores.has(item))scores.set(item,[fixed,fixed]);
              scores.get(item)[k]--;
            }
            if(!to.has(item)){
              const direction=k?'added':'removed';
              changes.push({mode,unit,root,side,direction,item});
              changed=true;
              if(inFocus){if(k)gain12++;else loss12++}
            }
          }
        }
        if(changed){changed87++;if(inFocus)changed12++}
      }
      const keys=Array.from(scores.keys()), universe65=keys.length;
      const a=Int16Array.from(keys,n=>scores.get(n)[0]),b=Int16Array.from(keys,n=>scores.get(n)[1]);
      let strict65=0,pairs65=0;
      // Enumerate every unordered pair. An exact tie gives zero.
      for(let i=0;i<keys.length;i++)for(let j=0;j<i;j++) {
        pairs65++;
        if((a[i]-a[j])*(b[i]-b[j])<0) {
          strict65++;
          const [u,v]=a[i]<a[j]?[i,j]:[j,i];
          flips.push({mode,unit,omitted1:keys[u],omitted2:keys[v],base_1:a[u],split_1:b[u],base_2:a[v],split_2:b[v]});
        }
      }
      totals.push({mode,unit,before12,after12,loss12,gain12,changed12,before65,after65,changed87,universe65,pairs65,strict65});
    }
  }
  progress(97,'比对三张原始结果表');
  for(const [key,rows] of [['incidence',totals],['changes',changes],['switches',flips]]) {
    const canon=list=>JSON.stringify(list.map(row=>JSON.stringify(Object.keys(row).sort().map(k=>[k,String(row[k])]))).sort());
    assert(canon(rows)===canon(table(key)),key+' 的逐项核对失败');
  }
  return {totals,changes,flips};
}
if(typeof module!=='undefined') module.exports=reproduce;
