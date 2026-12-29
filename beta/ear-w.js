/* 把麥克風聲音降到 16 kHz，每 40 毫秒送一包給 ear.js。裝置的取樣率不管是 44.1k 或 48k 都可以 */
registerProcessor('ear',class extends AudioWorkletProcessor{
 constructor(){super();this.b=new Float32Array(640);this.n=0;this.p=0;this.s=0;this.c=0;this.k=16000/sampleRate}
 process(i){const x=i[0][0];if(x)for(let j=0;j<x.length;j++){this.s+=x[j];this.c++;this.p+=this.k;if(this.p>=1){this.p-=1;this.b[this.n++]=this.s/this.c;this.s=0;this.c=0;if(this.n===640){this.port.postMessage(this.b.slice());this.n=0}}}return true}});
