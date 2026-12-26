/* 辨識在另一個執行緒算，畫面不會卡 */
let k=null,ready=false;
onmessage=async e=>{const m=e.data;try{
 if(m.pcm){if(ready)k.push(m.pcm);return}
 if(m.ctx){if(ready)k.ctx(m.ctx);return}
 if(m.reset){if(ready)k.q=k.q.then(()=>{k.reset();k.pre=[];k.C=null;k.cont=null;k.fl=0});return}
 if(m.init){importScripts('ort.wasm.min.js','kw.js?v=31');ort.env.wasm.numThreads=1;ort.env.wasm.wasmPaths=new URL('./',location.href).href;ort.env.logLevel='error';
  const b=u=>fetch(u).then(r=>{if(!r.ok)throw new Error(u+' '+r.status);return r.arrayBuffer()}).then(x=>new Uint8Array(x));
  /* 大檔壓縮後切成幾塊存放，這裡接回來 */
  const z=async L=>{const p=await Promise.all(L.map(b));return new Uint8Array(await new Response(new Blob(p).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())};
  const [wasm,enc,dec,joi,tokens,states]=await Promise.all([z(['w0.bin','w1.bin']),z(['e0.bin']),b('dec.onnx'),b('joi.onnx'),fetch('tokens.txt').then(r=>r.text()),fetch('states.json').then(r=>r.json())]);
  ort.env.wasm.wasmBinary=wasm.buffer;k=new KW({ort,enc,dec,joi,tokens,states,on:x=>postMessage(x)});await k.init();const t=performance.now();for(let i=0;i<4;i++)await k.warm();const ms=(performance.now()-t)/4;ready=true;postMessage({ready:1,ms:Math.round(ms)})}
 }catch(err){postMessage({fatal:String(err&&err.message||err).slice(0,80)})}};
