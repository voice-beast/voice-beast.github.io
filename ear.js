/* Voice Beast「耳朵」：只聽數字、方向、顏色的小型辨識，整個在瀏覽器裡跑，聲音不送出去。
   模型用合成語音＋AudioMNIST（MIT, soerenab）訓練。EAR.load(url) → new EAR.Stream(cb).push(Float32Array 16k) */
(function(g){
const SR=16000,W=400,H=160,NF=512,NM=40;
const win=new Float32Array(W);for(let i=0;i<W;i++)win[i]=.5-.5*Math.cos(2*Math.PI*i/W);
const FB=(()=>{const m=f=>2595*Math.log10(1+f/700),im=x=>700*(Math.pow(10,x/2595)-1),a=m(60),b=m(7600),p=[];for(let i=0;i<NM+2;i++)p.push(im(a+(b-a)*i/(NM+1)));const o=[];for(let k=0;k<NM;k++){const r=[];for(let j=0;j<=NF/2;j++){const f=j*SR/NF,v=Math.max(0,Math.min((f-p[k])/(p[k+1]-p[k]),(p[k+2]-f)/(p[k+2]-p[k+1])));if(v>0)r.push(j,v)}o.push(r)}return o})();
const rev=new Uint16Array(NF),cs=new Float32Array(NF/2),sn=new Float32Array(NF/2);for(let i=0;i<NF;i++){let r=0;for(let b=0;b<9;b++)if(i>>b&1)r|=1<<(8-b);rev[i]=r}for(let i=0;i<NF/2;i++){cs[i]=Math.cos(2*Math.PI*i/NF);sn[i]=-Math.sin(2*Math.PI*i/NF)}
const re=new Float32Array(NF),im=new Float32Array(NF),pw=new Float32Array(NF/2+1);
function mel(x,o){for(let i=0;i<NF;i++){const j=rev[i];re[i]=j<W?x[o+j]*win[j]:0;im[i]=0}
 for(let s=2;s<=NF;s<<=1){const h=s>>1,st=NF/s;for(let i=0;i<NF;i+=s)for(let k=0;k<h;k++){const c=cs[k*st],d=sn[k*st],a=i+k,b=a+h,tr=re[b]*c-im[b]*d,ti=re[b]*d+im[b]*c;re[b]=re[a]-tr;im[b]=im[a]-ti;re[a]+=tr;im[a]+=ti}}
 for(let j=0;j<=NF/2;j++)pw[j]=re[j]*re[j]+im[j]*im[j];const f=new Float32Array(NM);for(let k=0;k<NM;k++){const r=FB[k];let s=0;for(let i=0;i<r.length;i+=2)s+=pw[r[i]]*r[i+1];f[k]=(Math.log(s+1e-4)+2)/4}return f}
let M=null;
function parse(ab){const dv=new DataView(ab),n=dv.getUint32(4,true),h=JSON.parse(new TextDecoder().decode(new Uint8Array(ab,8,n))),base=8+n,L={};
 for(const [nm,[o,i,k],off] of h.L){const s=new Float32Array(ab.slice(base+off,base+off+4*o)),b=new Float32Array(ab.slice(base+off+4*o,base+off+8*o)),q=new Int8Array(ab,base+off+8*o,o*i*k),w=new Float32Array(q.length);for(let a=0;a<o;a++)for(let j=0;j<i*k;j++)w[a*i*k+j]=q[a*i*k+j]*s[a];L[nm]={o,i,k,w,b}}
 return {voc:h.voc,id:Object.fromEntries(h.voc.map((v,i)=>[v,i])),bl:h.bl,L}}
/* 逐格卷積：hist 是最近幾格輸入 */
function full(l,xs){const {o,i,k,w,b}=l,y=new Float32Array(o);for(let a=0;a<o;a++){let s=b[a],p=a*i*k;for(let c=0;c<i;c++)for(let t=0;t<k;t++)s+=w[p++]*xs[t][c];y[a]=s}return y}
function dw(l,xs){const {o,k,w,b}=l,y=new Float32Array(o);for(let a=0;a<o;a++){let s=b[a],p=a*k;for(let t=0;t<k;t++)s+=w[p+t]*xs[t][a];y[a]=s}return y}
function pt(l,x){const {o,i,w,b}=l,y=new Float32Array(o);for(let a=0;a<o;a++){let s=b[a],p=a*i;let c=0;for(;c+3<i;c+=4)s+=w[p+c]*x[c]+w[p+c+1]*x[c+1]+w[p+c+2]*x[c+2]+w[p+c+3]*x[c+3];for(;c<i;c++)s+=w[p+c]*x[c];y[a]=s}return y}
const relu=x=>{for(let i=0;i<x.length;i++)if(x[i]<0)x[i]=0;return x};
class Stream{constructor(cb){this.cb=cb;this.reset()}
 reset(){const z=n=>new Float32Array(n),C=M.L.c1.o;this.buf=new Float32Array(0);this.h1=Array.from({length:5},()=>z(NM));this.h2=Array.from({length:5},()=>z(C));this.n1=0;this.n2=0;this.t=0;this.hb=M.bl.map(([k,d])=>Array.from({length:(k-1)*d+1},()=>z(C)));this.nb=M.bl.map(()=>0)}
 push(x){const b=new Float32Array(this.buf.length+x.length);b.set(this.buf);b.set(x,this.buf.length);let o=0;for(;o+W<=b.length;o+=H)this.frame(mel(b,o));this.buf=b.slice(o)}
 frame(f){this.h1.shift();this.h1.push(f);if(this.n1++%2)return;const y=relu(full(M.L.c1,this.h1));this.h2.shift();this.h2.push(y);if(this.n2++%2)return;let v=relu(dw(M.L.c2,this.h2));
  for(let i=0;i<M.bl.length;i++){const [k,d,la]=M.bl[i],h=this.hb[i];h.shift();h.push(v);if(this.nb[i]++<la*d)return;const xs=[];for(let j=0;j<k;j++)xs.push(h[j*d]);const r=h[h.length-1-la*d],q=pt(M.L['q'+i],relu(pt(M.L['p'+i],relu2(dw(M.L['d'+i],xs)))));v=new Float32Array(q.length);for(let a=0;a<v.length;a++)v[a]=Math.max(0,r[a]+q[a])}
  const o=pt(M.L.o,v);let mx=-1e9,s=0;for(const a of o)if(a>mx)mx=a;for(const a of o)s+=Math.exp(a-mx);s=mx+Math.log(s);for(let a=0;a<o.length;a++)o[a]-=s;this.cb(o,this.t++)}}
const relu2=x=>x; // depthwise 後面沒有 relu
/* 等一個「該念的詞」：cost＝它比最像的答案差多少；小於門檻就算念到 */
class Wait{constructor(){this.set([])}
 set(seqs){this.S=seqs.map(Y=>({Y,tok:Y.map(()=>1e9),blk:Y.map(()=>1e9)}));this.best=1e9}
 step(lp){let mx=-1e9;for(const a of lp)if(a>mx)mx=a;let best=1e9;for(const s of this.S){const {Y,tok,blk}=s,L=Y.length,nt=[],nb=[];for(let i=0;i<L;i++){const pre=i===0?0:Math.min(blk[i-1],Y[i-1]!==Y[i]?tok[i-1]:1e9);nt.push(Math.min(tok[i],pre)+mx-lp[Y[i]]);nb.push(Math.min(tok[i],blk[i])+mx-lp[0])}s.tok=nt;s.blk=nb;if(nt[L-1]<best)best=nt[L-1]}if(best<this.best)this.best=best;return best}}
g.EAR={get ready(){return !!M},get id(){return M.id},get voc(){return M.voc},parse:ab=>{M=parse(ab)},load:async u=>{if(!M)M=parse(await(await fetch(u)).arrayBuffer());return true},Stream,Wait}
})(typeof window==='undefined'?globalThis:window);
