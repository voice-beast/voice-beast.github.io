/* Voice Beast 耳朵 2：用真人語音訓練的公開模型（sherpa-onnx KWS zipformer zh-en 3M，k2-fsa，Apache-2.0），
   在瀏覽器裡用 onnxruntime-web（MIT）算。聲音不離開這台裝置。
   遊戲知道下一個該念什麼，所以不做「聽寫」，而是問：這段聲音比較像該念的，還是比較像別的數字？
   new KW({ort,files}) → .init() → .ctx({key,chain,rivals}) → .push(Float32Array 640 點, 16 kHz) → on({hit|end|heard}) */
(function(g){
const NF=512,W=400,H=160,NM=80,D=320;
const win=new Float32Array(W);for(let i=0;i<W;i++)win[i]=Math.pow(.5-.5*Math.cos(2*Math.PI*i/(W-1)),.85);
const mel=f=>1127*Math.log(1+f/700);
const FB=(()=>{const a=mel(20),b=mel(7600),d=(b-a)/(NM+1),o=[];for(let k=0;k<NM;k++){const l=a+k*d,c=l+d,r=c+d,q=[];for(let j=0;j<NF/2;j++){const m=mel(j*16000/NF);if(m>l&&m<r)q.push(j,m<=c?(m-l)/(c-l):(r-m)/(r-c))}o.push(q)}return o})();
const rev=new Uint16Array(NF),cs=new Float32Array(NF/2),sn=new Float32Array(NF/2);for(let i=0;i<NF;i++){let r=0;for(let b=0;b<9;b++)if(i>>b&1)r|=1<<(8-b);rev[i]=r}for(let i=0;i<NF/2;i++){cs[i]=Math.cos(2*Math.PI*i/NF);sn[i]=-Math.sin(2*Math.PI*i/NF)}
const re=new Float32Array(NF),im=new Float32Array(NF),fr=new Float32Array(NF);
function fbank(x,o,out,oo){let m=0;for(let i=0;i<W;i++)m+=x[o+i];m/=W;for(let i=0;i<W;i++)fr[i]=x[o+i]-m;for(let i=W-1;i>0;i--)fr[i]-=.97*fr[i-1];fr[0]-=.97*fr[0];
 for(let i=0;i<NF;i++){const j=rev[i];re[i]=j<W?fr[j]*win[j]:0;im[i]=0}
 for(let s=2;s<=NF;s<<=1){const h=s>>1,st=NF/s;for(let i=0;i<NF;i+=s)for(let k=0;k<h;k++){const c=cs[k*st],d=sn[k*st],a=i+k,b=a+h,tr=re[b]*c-im[b]*d,ti=re[b]*d+im[b]*c;re[b]=re[a]-tr;im[b]=im[a]-ti;re[a]+=tr;im[a]+=ti}}
 for(let k=0;k<NM;k++){const r=FB[k];let s=0;for(let i=0;i<r.length;i+=2){const j=r[i];s+=(re[j]*re[j]+im[j]*im[j])*r[i+1]}out[oo+k]=Math.log(Math.max(s,1.1920929e-7))}}
const P={cov:2,early:3,single:4,multi:6,loose:4,free:7,sil:5,gap:3,chain:2,lead:2.5,near:2,vo:6,vm:1,freeC:3,quiet:3,close:20};
class KW{
 constructor(o){this.o=o;this.on=o.on||(()=>{});this.T=o.T||29;this.S=o.S||16;this.P=Object.assign({},P,o.P);this.q=Promise.resolve();this.C=null;this.dc=new Map();this.tries=0}
 async init(){const {ort,enc,dec,joi,tokens}=this.o,op={executionProviders:['wasm'],graphOptimizationLevel:'all'};
  this.e=await ort.InferenceSession.create(enc,op);this.d=await ort.InferenceSession.create(dec,op);this.j=await ort.InferenceSession.create(joi,op);
  this.tk={};for(const l of tokens.split('\n')){const i=l.lastIndexOf(' ');if(i>0)this.tk[l.slice(0,i)]=+l.slice(i+1)}
  /* 聲調不影響數字，念快時「十」會變成「之、日、只」：同一類的音一起算（該念的和其他答案都一樣放寬） */
  const nt=x=>/^[A-Z]/.test(x)?x.replace(/\d$/,''):x.normalize('NFD').replace(/[\u0300\u0301\u0304\u030c]/g,'').normalize('NFC'),cl={zh:'sh',r:'sh',ch:'sh',z:'s',c:'s',x:'q'},gp={};
  for(const k in this.tk){let c=nt(k);c=cl[c]||c;(gp[c]=gp[c]||[]).push(this.tk[k])}this.al={};for(const k in this.tk){let c=nt(k);c=cl[c]||c;this.al[this.tk[k]]=gp[c]}
  /* 近音：三≈髒、八≈趴慢、六≈流有、七≈期 */
  const NR=[['an','ang'],['en','eng'],['in','ing'],['b','p','m'],['l','n'],['iu','ou','iou'],['sh','s'],['q','j'],['w','h'],['ian','iang'],['uan','uang'],['F','V','B'],['S','Z','TH'],['T','D'],['K','G'],['IH','IY','EH'],['AO','AA','OW'],['N','M']],of={};
  for(const k in this.tk){let c=nt(k);c=cl[c]||c;of[this.tk[k]]=c}this.nr={};for(const k in this.tk){const i=this.tk[k],c=of[i],o=[];for(const g of NR)if(g.includes(c))for(const x of g)if(x!==c&&gp[x])o.push(...gp[x]);this.nr[i]=o}
  /* 英文念快時，模型常寫成中文的音（one → w en、seven → s an f en），排整列時當成同一個 */
  const XR={W:'w u',N:'n l an en in ang',F:'f h',V:'w f',S:'s sh q',T:'t d j q ch',TH:'s sh d zh t',R:'r l w uei ui',K:'k g',D:'d t',L:'l',UW:'u iu ou ui u:',IY:'i in ing ei',IH:'i in ing',AO:'o ou uo eng ang u',AY:'ai an ang a ei',AH:'e en an uan a o eng',EH:'ai an ian ia iao i',EY:'ei ai',ER:'er e ou',HH:'h',Z:'s',M:'m',B:'b',AW:'ao ou'},SP={UW:['OW'],AH:['EH','IH','AE'],AE:['EH','AH'],EY:['AH','IH','IY','EH'],AY:['AH','EY','OW'],AO:['OW','AA'],F:['P','B'],V:['F','D','B'],TH:['DH','T','D'],EH:['IH','AH','EY','AE'],W:['R'],N:['NG','M']};
  this.xr={};for(const k in this.tk){const c=of[this.tk[k]],o=[];if(XR[c])for(const x of XR[c].split(' '))o.push(...(gp[x]||[]));if(SP[c])for(const x of SP[c])o.push(...(gp[x]||[]));this.xr[this.tk[k]]=o}
  this.ar={};for(const k in this.tk)this.ar[this.tk[k]]=/^[A-Z]/.test(k);this.cd=new Set();for(const k in this.tk)if(/^(N|T|K|S|D|V)$/.test(k))this.cd.add(this.tk[k]);
  /* 母音：一個音節一個，用來數「有沒有真的又念了一個字」 */
  this.vw={};for(const k in this.tk)if(/^[A-Z]+\d$/.test(k)||(!/^[A-Z<]/.test(k)&&!/^(y|w)$/.test(k)&&/[aeiouü]/.test(k.normalize('NFD').replace(/[\u0300-\u0304\u030c]/g,''))))this.vw[this.tk[k]]=1;
  this.st=this.o.states;this.pre=[];this.x=new Float32Array(0);this.reset();await this.warm()}
 async warm(){this.open=true;this.zero();await this.chunk(new Float32Array(this.T*NM));await this.lp([[0,0]]);this.reset()}
 zero(){const o=this.o.ort;this.cache={};for(const [n,sh,t] of this.st){const k=sh.reduce((a,b)=>a*b,1);this.cache[n]=t==='int64'?new o.Tensor('int64',new BigInt64Array(k),sh):new o.Tensor('float32',new Float32Array(k),sh)}this.E=[];this.L=new Map();this.F=[];this.fp=0;this.G=[];this.H=[];this.lo=0;this.t0=0;this.ta=0;this.pend=false;this.cp=[];this.done=false}
 reset(){this.ld=0;this.sq=0;this.nw=false;this.pk=0;this.open=false;this.loud=0;this.quiet=0;this.zero();this.x=new Float32Array(0)}
 async chunk(f){const o=this.o.ort,r=await this.e.run({x:new o.Tensor('float32',f,[1,this.T,NM]),...this.cache});const e=r.encoder_out.data,n=e.length/D;for(const [k] of this.st)this.cache[k]=r['new_'+k];for(let i=0;i<n;i++)this.E.push(e.slice(i*D,i*D+D))}
 async decOut(cs){const o=this.o.ort,m=cs.filter(c=>!this.dc.has(c[0]*999+c[1]));if(!m.length)return;const y=new BigInt64Array(m.length*2);m.forEach((c,i)=>{y[2*i]=BigInt(c[0]);y[2*i+1]=BigInt(c[1])});const r=(await this.d.run({y:new o.Tensor('int64',y,[m.length,2])})).decoder_out.data;m.forEach((c,i)=>this.dc.set(c[0]*999+c[1],r.slice(i*D,i*D+D)))}
 /* 每個「前兩個音」需要的各格機率：只補算新的格 */
 async lp(cs){const o=this.o.ort,seen=new Set(),J=[];await this.decOut(cs);for(const c of cs){const k=c[0]*999+c[1];if(seen.has(k))continue;seen.add(k);let a=this.L.get(k);if(!a)this.L.set(k,a=[]);for(let t=this.lo;t<this.E.length;t++)if(!a[t])J.push([a,t,k])}
  if(!J.length)return;const n=J.length,e=new Float32Array(n*D),d=new Float32Array(n*D);J.forEach(([,t,k],i)=>{e.set(this.E[t],i*D);d.set(this.dc.get(k),i*D)});
  const l=(await this.j.run({encoder_out:new o.Tensor('float32',e,[n,D]),decoder_out:new o.Tensor('float32',d,[n,D])})).logit.data,V=l.length/n;
  J.forEach(([a,t],i)=>{let m=-1e9,s=0;const b=i*V;for(let j=0;j<V;j++)if(l[b+j]>m)m=l[b+j];for(let j=0;j<V;j++)s+=Math.exp(l[b+j]-m);s=m+Math.log(s);const q=new Float32Array(V);for(let j=0;j<V;j++)q[j]=l[b+j]-s;a[t]=q})}
 ids(s){return s.split(' ').map(x=>{const v=this.tk[x];if(v===undefined)throw new Error('tok '+x);return v})}
 /* P：從 t0 起念完前面的字、到每一格為止的分數；接上 Y 之後的同一種分數 */
 ext(P,h,Y,t0){const T=this.E.length;let c=h;for(const y of Y){const La=this.L.get(c[0]*999+c[1]),n=[c[1],y],Lb=this.L.get(n[0]*999+n[1]),Q=new Float32Array(T),I=new Int16Array(T),A=this.al[y],i0=P.i,N=this.nr[y],np=this.P.near;let q=-1e9,w=t0;for(let t=t0;t<T;t++){let e=La[t][y];for(let i=0;i<A.length;i++)if(La[t][A[i]]>e)e=La[t][A[i]];for(let i=0;i<N.length;i++)if(La[t][N[i]]-np>e)e=La[t][N[i]]-np;const a=q+Lb[t][0],b=(t>t0?P[t-1]:0)+e;if(b>a){q=b;w=i0&&t>t0?i0[t-1]:t}else q=a;Q[t]=q;I[t]=w}Q.i=I;P=Q;c=n}return [P,c]}
 empty(t0){const T=this.E.length,L=this.L.get(0),P=new Float32Array(T);let s=0;for(let t=t0;t<T;t++){s+=L[t][0];P[t]=s}return P}
 fresh(P){if(!P.i)return P;const q=P.slice();return q}
 static ctxs(h,Y){const o=[h];let c=h;for(const y of Y){c=[c[1],y];o.push(c)}return o}
 /* C＝{key, chain:[[寫法,…],…]（從現在該念的開始，後面幾個）, names, rivals:[[名字,寫法],…], cut:這段聲音作廢, tries} */
 ctx(C){const c={key:C.key,names:C.names,one:C.one,en:C.en,m:C.m,chain:C.chain.slice(0,8).map(v=>v.map(s=>this.ids(s))),far:C.chain.map(v=>v.map(s=>this.ids(s))),rivals:C.rivals.map(([n,s])=>[n,this.ids(s)])};
  this.q=this.q.then(()=>{if(C.cut||this.cont!==C.key){this.cp=[];this.t0=this.E.length;this.tries=0}this.first=new Set();for(const y of [...c.chain.map(v=>v[0]),...c.rivals.map(r=>r[1])])for(const i of [...this.al[y[0]],...this.nr[y[0]]])this.first.add(i);this.C=c;this.cont=null}).catch(e=>this.err(e));return this.q}
 err(e){this.on({err:String(e&&e.message||e)})}
 push(x){this.q=this.q.then(()=>this._push(x)).catch(e=>this.err(e));return this.q}
 vad(x){let e=0;for(let i=0;i<x.length;i++)e+=x[i]*x[i];e=Math.sqrt(e/x.length);const f=this.fl=this.fl?(e<this.fl?this.fl*.8+e*.2:this.fl*1.004):Math.min(e,.01);if(e>Math.max(f*3.5,this.o.min||.003)){this.loud++;this.ld++;this.quiet=0;if(this.sq&&this.ld>=4)this.nw=true}else{if(++this.quiet===4||(this.quiet>4&&!this.sq)){this.sq=1;this.ld=0}if(!this.open)this.loud=0}}
 async _push(x){this.vad(x);this.pk++;if(!this.open){this.pre.push(x);if(this.pre.length>10)this.pre.shift();if(this.loud<2)return;this.zero();this.open=true;this.ld=this.loud;this.pk=this.pre.length;let n=0;for(const p of this.pre)n+=p.length;const b=new Float32Array(n+200);n=200;for(const p of this.pre){b.set(p,n);n+=p.length}this.pre=[];this.x=b;this.on({talk:1})}
  else{const b=new Float32Array(this.x.length+x.length);b.set(this.x);b.set(x,this.x.length);this.x=b}
  let o=0;for(;o+W<=this.x.length;o+=H){const f=new Float32Array(NM);fbank(this.x,o,f,0);this.F.push(f)}this.x=this.x.slice(o);
  let ran=false;while(this.F.length>=this.T){const f=new Float32Array(this.T*NM);for(let i=0;i<this.T;i++)f.set(this.F[i],i*NM);this.F.splice(0,this.S);await this.chunk(f);ran=true}
  if(ran&&this.C)await this.judge();
  if(this.E.length>160&&this.quiet<this.P.close)this.trim();
  if(this.quiet>=this.P.close){const had=this.done,h=this.heard,vo=this.G.some(g=>g.b);this.reset();if(!had){this.tries++;this.on({end:1,key:this.C&&this.C.key,heard:h,vo})}this.heard=null}}
 /* 丟掉用不到的舊聲音（保留模型的記憶），所以連續念多久都不會漏、也不會越來越慢 */
 trim(){let d=Math.min(this.t0,this.ta)-4;if(this.E.length-d>240)d=this.E.length-160;if(d<40)return;this.E.splice(0,d);this.G.splice(0,d);this.H.splice(0,d);for(const a of this.L.values())a.splice(0,d);this.lo=Math.max(0,this.lo-d);this.pk-=d;if(this.t0<d){this.t0=0;this.cp=[]}else this.t0-=d;this.ta=Math.max(0,this.ta-d)}
 vs(Y){let n=0;for(const y of Y)if(this.vw[y])n++;return n}
 /* 上一個過關之後，又念了幾個音節 */
 fresh2(t0,cp){let n=0;for(let t=t0;t<this.H.length;t++)if(this.vw[this.H[t].b])n++;return n-(cp.length?this.vs(cp[cp.length-1]):0)}
 async judge(){if(this.E.length-this.t0<4)return;await this.greedy();await this.greedyL();
  if(await this.look(this.t0,this.cp,true))return;
  /* 前面有一段聽不懂：從最近兩個停頓重新開始對 */
  const P=this.P,T=this.E.length,st=[];let run=0;for(let t=this.t0;t<T;t++){if(this.G[t].b){if(run>=P.gap&&this.first.has(this.G[t].b)&&t-2>this.t0+3&&t-2>=this.ta)st.push(t-2);run=0}else run++}
  for(const t of st.slice(-3).reverse())if(await this.look(t,[],false))return;
  this.follow()}
 /* 連續念時，只要一個字沒聽準，上面「整串都要對」的比法就會一直等到停頓。
    這裡把聽到的音排成一列，容許幾個音不對，找出現在念到第幾個。沒有真的念出來的不算。 */
 follow(){const C=this.C,G=this.H;if(!C||C.one)return false;const Q=[],W=[];for(let t=this.t0;t<G.length;t++)if(G[t].b){Q.push(G[t].b);W.push(t)}
  const cp=this.cp.length?this.cp[this.cp.length-1]:null,n=Q.length;if(n-(cp?cp.length:0)<2||n>80)return false;
  const sb=(q,y)=>this.al[y].includes(q)?0:this.xr[y].includes(q)?.2:this.nr[y].includes(q)?.4:1,INS=.9,DEL=.8,dl=y=>this.cd.has(y)?.4:DEL;
  /* c：成本；a：這個數字從第幾個音開始。回傳念完、以及只念到一半的成本 */
  const run=(R,Y)=>{let c=R.map((v,q)=>v),a=R.map((v,q)=>q);const P=[];for(let q=1;q<=n;q++)if(c[q-1]+INS<c[q]){c[q]=c[q-1]+INS;a[q]=a[q-1]}P.push(c[n]);for(const y of Y){const d=new Array(n+1),b=new Array(n+1);for(let q=0;q<=n;q++){d[q]=c[q]+dl(y);b[q]=a[q];if(q){const m=c[q-1]+sb(Q[q-1],y);if(m<=d[q]){d[q]=m;b[q]=a[q-1]}if(d[q-1]+INS<d[q]){d[q]=d[q-1]+INS;b[q]=b[q-1]}}}c=d;a=b;P.push(c[n])}return {c,a,part:Math.min(...P.slice(0,-1))}};
  const base=[];for(let q=0;q<=n;q++)base.push(.35*q);let R=base.map(x=>x+(cp?.3:0));if(cp){const z=run(base,cp);R=R.map((v,q)=>Math.min(v,z.c[q]))}const R0=R;
  const F=[],ch=C.far;let c0=null;for(let i=0;i<ch.length;i++){let b=null;const from=i?R.map((v,q)=>Math.min(v,R0[q]+.3*i)):R;for(const Y of ch[i]){const z=run(from,Y);if(i===0)c0=c0===null?z.part:Math.min(c0,z.part);else F[i-1].part=Math.min(F[i-1].part,z.part);if(!b)b={c:z.c.slice(),a:z.a.slice(),y:z.c.map(()=>Y),from,part:1e9};else for(let q=0;q<=n;q++)if(z.c[q]<b.c[q]){b.c[q]=z.c[q];b.a[q]=z.a[q];b.y[q]=Y}}F.push(b);R=b.c}
  let k=0,best=c0;for(let i=0;i<F.length;i++){const c=Math.min(F[i].c[n],F[i].part);if(c<best-.05){best=c;k=i+1}}if(!k)return false;
  /* 往回走，看每個數字用掉幾個音 */
  let end=n;{let bc=F[k-1].c[n],bq=n;for(let q=n-1;q>=0&&n-q<8;q--){/* 後面還有念到一半的下一個 */const rest=this.tailCost(Q,q,ch[k]||[],sb,INS,dl),v=F[k-1].c[q]+rest;if(v<bc-.01){bc=v;bq=q}}end=bq}
  let q=end,i=k-1,got=0,len=0,used=0,st=null,y0=null,lc=0;while(i>=0){const f=F[i],a=f.a[q],y=f.y[q];if(i===k-1){st=a;y0=y;lc=f.c[q]-f.from[a]}const u=q-a;if(u>=y.length*.5){got++;len+=y.length;used+=u}q=a;if(i&&R0[a]+.3*i<F[i-1].c[a])break;i--}
  /* 前面聽不懂的那一段：有念出聲，就算是中間那幾個數字 */
  let lost=0;if(i>=0){let a=q-(cp?cp.length:0);while(i>0&&a>=ch[i-1][0].length*.6){a-=ch[i-1][0].length;lost++;i--}}
  const cost=F[k-1].c[end]-base[q];const jump=i>=0;got+=lost;this.fdbg={k,got,cost,len,lc,best,c0,n,end};
  if(!got||cost>.3*len+.1||lc>.34*y0.length||c0-best<1||(jump&&len<6))return false;
  if(k===1){let rb=1e9;for(const [,Y] of C.rivals){const v=run(R0,Y).c[end];if(v<rb)rb=v}if(rb<=cost+.25)return false}
  const T=this.E.length;this.done=true;this.ld=0;this.sq=this.quiet>=3?1:0;this.nw=false;this.heard=null;this.tries=0;this.pend=end<n;this.t0=Math.max(this.t0,W[st]-1);this.cp=[y0];this.ta=T-2;this.lo=this.t0;this.cont=C.names[got]||null;this.C=null;this.on({hit:got,key:C.key,ms:this.quiet*40});return true}
 tailCost(Q,q,vs,sb,INS,dl){const m=Q.length-q;let b=m*INS;for(const Y of vs){let c=[];for(let j=0;j<=m;j++)c.push(j*INS);for(const y of Y){const d=[c[0]+dl(y)];for(let j=1;j<=m;j++)d.push(Math.min(c[j]+dl(y),c[j-1]+sb(Q[q+j-1],y),d[j-1]+INS));c=d;if(c[m]<b)b=c[m]}}return b}
 async look(t0,cp,main){const C=this.C,P=this.P,T=this.E.length,ended=this.quiet>=P.quiet&&T>=this.pk-this.quiet+P.cov,X=(p,h,y)=>this.ext(this.fresh(p),h,y,t0);
  let pre=[];for(const y of cp)pre=pre.concat(y);const need=KW.ctxs([0,0],pre),h=need[need.length-1],ch=C.one?[C.chain[0]]:C.chain;
  for(const v of ch[0]){let c=h;const q=KW.ctxs(c,v);need.push(...q);c=q[q.length-1];for(let i=1;i<ch.length;i++){const q=KW.ctxs(c,ch[i][0]);need.push(...q);c=q[q.length-1]}}
  await this.lp(need);const [B,hb]=X(this.empty(t0),[0,0],pre),S0=B[T-1];
  let s1=-1e9,v1=0;ch[0].forEach((v,i)=>{const s=X(B,hb,v)[0][T-1];if(s>s1){s1=s;v1=i}});
  let best=s1,bk=1,lead=99;const W=[];{let [R,c]=X(B,hb,ch[0][v1]);W.push(R.i[T-1]);const sc=[s1];for(let i=1;i<ch.length;i++){[R,c]=X(R,c,ch[i][0]);W.push(R.i[T-1]);sc.push(R[T-1]);if(R[T-1]>best){best=R[T-1];bk=i+1}}lead=bk>1?best-Math.max(...sc.slice(0,bk-1)):best-S0}
  /* 中間漏聽、但接下來的很清楚（隔一個以上時要連續兩個都對）：一起算 */
  let sk=0;if(!main&&ch.length>2){const L=ch.length;for(let i=1;i<L-1;i++){const m=[];let c=hb;for(let j=i;j<Math.min(L,i+3);j++){const q=KW.ctxs(c,ch[j][0]);m.push(...q);c=q[q.length-1]}await this.lp(m);let R=B;c=hb;for(let j=i;j<Math.min(L,i+3);j++){[R,c]=X(R,c,ch[j][0]);if((j>i||i===1)&&R[T-1]>best+(i>1?1:0)){best=R[T-1];bk=j+1;sk=i;lead=0}}}}
  const rn=[];for(const [,y] of C.rivals)rn.push(...KW.ctxs(hb,y));await this.lp(rn);
  let rb=-1e9,rname=null;for(const [n,y] of C.rivals){if(sk&&ch.slice(sk,bk).some(v=>v.some(z=>z.length===y.length&&z.every((q,i)=>q===y[i]))))continue;const s=X(B,hb,y)[0][T-1];if(s>rb){rb=s;rname=n}}
  const fr=this.G[T-1].s-(t0?this.G[t0-1].s:0);this.dbg={s1,best,bk,lead,sk,S0,rb,rname,fr,t0,T,ended,main,tries:this.tries};
  if(main)this.heard=rb>best&&rb>S0+2&&rb>fr-P.free?rname:null;
  const m=(C.m||P.single)+P.loose*Math.min(this.tries,2),n=T-t0;let k=0;
  if(bk>=2&&best>=S0+1&&best>=rb+P.chain&&best>=fr-P.freeC-P.free/4*bk&&n>=5*(bk-sk)){k=ended||lead>=P.lead?bk:bk-1;if(sk&&k<=sk)k=0}
  else if(ended){const vo=this.G.slice(Math.max(t0,this.ta+3)).some(g=>g.b)&&this.ld>=3; /* 上一個過關之後，確實又有人開口 */
   if(s1>=S0+(vo?-P.vo:cp.length?1.5:main?-P.sil:0)&&s1>=rb-m-(vo?P.vm:0)&&s1>=fr-P.free-P.loose*Math.min(this.tries,2))k=1}
  else if(bk===1&&s1>=S0+P.lead&&s1>=rb+(main?P.early:P.early+1)&&s1>=fr-P.free*.6)k=1;
  /* 念一聲只算一個：同一聲的尾音不能再拿去過下一個；漏掉的只有真的念過才一起算 */
  let nb=k-sk;if(k){const nv=this.fresh2(t0,cp),again=this.done||cp.length>0;if(again&&!this.nw&&(C.one||(nv<1&&!this.pend)))return false;
   const V=ch.map((v,i)=>i?this.vs(v[0]):Math.min(...v.map(y=>this.vs(y))));if(sk){let a=0;for(let i=0;i<k;i++)a+=V[i];if(a>3&&nv>=a*.75)nb=k}
   else if(k>1){let a=V[0];nb=1;while(nb<k&&nv>=(a+=V[nb])*.6)nb++;if(nb<k)k=nb}}
  if(!k)return false;
  this.pend=!sk&&bk>k&&lead>=0;this.done=true;this.ld=0;this.sq=this.quiet>=3?1:0;this.nw=false;this.heard=null;this.tries=0;this.t0=t0;this.ta=T-2;this.cp=cp.slice();for(let i=sk;i<k;i++)this.cp.push(i===0?ch[0][v1]:ch[i][0]);
  if(!sk){let w;if(k===1){w=X(B,hb,ch[0][v1])[0].i[T-1]}else{let [R,c]=X(B,hb,ch[0][v1]);for(let i=1;i<k;i++)[R,c]=X(R,c,ch[i][0]);w=R.i[T-1]}if(w-1>t0){this.t0=w-1;this.cp=[this.cp[this.cp.length-1]]}}this.lo=this.t0;this.cont=C.names[nb]||null;this.C=null;this.on({hit:nb,key:C.key,ms:this.quiet*40});return true}
 /* 只用目前語言的音再聽一次：念英文數字時，模型常整段聽成中文 */
 async greedyL(){const H=this.H,en=this.C&&this.C.en;let h=H.length?H[H.length-1].h:[0,0];for(let t=H.length;t<this.E.length;t++){const key=h[0]*999+h[1],a=this.L.get(key);if(!a||!a[t])await this.lp([h]);const q=this.L.get(key)[t];let b=0;for(let i=1;i<q.length;i++)if(q[i]>q[b])b=i;if(b){let c=0;for(let i=1;i<q.length;i++)if(this.ar[i]===en&&(!c||q[i]>q[c]))c=i;b=c}if(b)h=[h[1],b];H.push({b,h})}}
 async greedy(){const G=this.G;let h=G.length?G[G.length-1].h:[0,0],s=G.length?G[G.length-1].s:0;for(let t=G.length;t<this.E.length;t++){const a=this.L.get(h[0]*999+h[1]);if(!a||!a[t])await this.lp([h]);const q=this.L.get(h[0]*999+h[1])[t];let b=0;for(let i=1;i<q.length;i++)if(q[i]>q[b])b=i;s+=q[b];if(b)h=[h[1],b];G.push({s,b,h})}}
}
g.KW=KW;g.kwFbank=fbank;
})(typeof self==='undefined'?globalThis:self);
