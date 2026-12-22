import fs from 'fs';await import('./ear.js');EAR.parse(new Uint8Array(fs.readFileSync(process.argv[2])).buffer);
const x=new Float32Array(new Uint8Array(fs.readFileSync('/tmp/t.f32')).buffer),o=[];const s=new EAR.Stream(l=>o.push(l));const t=performance.now();for(let i=0;i<x.length;i+=1600)s.push(x.subarray(i,i+1600));const ms=performance.now()-t;
const r=new Float32Array(new Uint8Array(fs.readFileSync('/tmp/t.out')).buffer),V=EAR.voc.length;let d=0,n=0;for(let t=12;t<o.length;t++)for(let k=0;k<V;k++)if(r[t*V+k]>-6){d=Math.max(d,Math.abs(o[t][k]-r[t*V+k]));n++}
console.log('frames',o.length,r.length/V,'max diff',d.toFixed(3),n,'audio s',x.length/16000,'ms',ms.toFixed(0),o.map(l=>EAR.voc[l.indexOf(Math.max(...l))]).join(''))
