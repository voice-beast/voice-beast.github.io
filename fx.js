'use strict';
/* Voice Crown 音效版（fx.js＋fx.css）
   全部聲音都是程式即時產生，沒有任何音檔。做法是包住 index.html 裡的 good()、show() 等函式，
   所以 index.html 只多兩行（引入 fx.css、fx.js），和線上每天更新的版本合併時不會打架。
   最重要的限制：玩的時候麥克風開著。音效要短、要小聲、不能像人聲，也不能放音樂，否則會被當成玩家在念。 */
(()=>{
const zh=()=>lang==='zh',L=(a,b)=>zh()?a:b;
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
/* ---------- 聲音 ---------- */
let A=null,out,sfx,mus,rev,on=S.get('snd',1)!==0,noise;
function audio(){
 if(A){if(A.state!=='running')A.resume().catch(()=>{});return A}
 const C=window.AudioContext||window.webkitAudioContext;if(!C)return null;
 try{A=new C()}catch(e){return null}
 const lim=A.createDynamicsCompressor();lim.threshold.value=-14;lim.ratio.value=8;lim.connect(A.destination);
 out=A.createGain();out.gain.value=on?1:0;out.connect(lim);
 sfx=A.createGain();sfx.connect(out);mus=A.createGain();mus.gain.value=0;mus.connect(out);
 const n=A.sampleRate*1.1|0,b=A.createBuffer(2,n,A.sampleRate);for(let c=0;c<2;c++){const d=b.getChannelData(c);for(let i=0;i<n;i++)d[i]=(Math.random()*2-1)*Math.pow(1-i/n,3)}
 rev=A.createConvolver();rev.buffer=b;const rg=A.createGain();rg.gain.value=.22;rev.connect(rg);rg.connect(out);
 noise=A.createBuffer(1,A.sampleRate,A.sampleRate);{const d=noise.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1}
 return A}
const hz=m=>440*Math.pow(2,(m-69)/12);
function tone(m,at,len,vol,{type='triangle',to=null,bus=sfx,wet=0,att=.004}={}){
 const o=A.createOscillator(),g=A.createGain();o.type=type;o.frequency.setValueAtTime(hz(m),at);if(to!=null)o.frequency.exponentialRampToValueAtTime(hz(to),at+len);
 g.gain.setValueAtTime(0,at);g.gain.linearRampToValueAtTime(vol,at+att);g.gain.exponentialRampToValueAtTime(.0004,at+len);
 o.connect(g);g.connect(bus);if(wet)g.connect(rev);o.start(at);o.stop(at+len+.02)}
function hiss(at,len,vol,f,{q=1,to=null,bus=sfx,type='bandpass'}={}){
 const s=A.createBufferSource(),b=A.createBiquadFilter(),g=A.createGain();s.buffer=noise;s.loop=true;b.type=type;b.Q.value=q;b.frequency.setValueAtTime(f,at);if(to)b.frequency.exponentialRampToValueAtTime(to,at+len);
 g.gain.setValueAtTime(vol,at);g.gain.exponentialRampToValueAtTime(.0004,at+len);s.connect(b);b.connect(g);g.connect(bus);s.start(at,Math.random()*.8);s.stop(at+len+.02)}
const SC=[0,2,4,7,9];/* 五聲音階：連擊愈多、音愈高，怎麼疊都好聽 */
const step=i=>72+12*Math.floor(i/5)+SC[i%5];
/* 麥克風開著時只留短促的敲擊聲，並且小聲一點 */
const listening=()=>!!(G&&G.running&&!TAP);
const FX={
 tap(){const t=A.currentTime;tone(79,t,.07,.16,{type:'sine'});hiss(t,.02,.06,5200)},
 go(){const t=A.currentTime;[60,67,72].forEach((m,i)=>tone(m,t+i*.07,.2,.2,{wet:1}));hiss(t+.14,.18,.12,900,{to:5000})},
 hit(c){const t=A.currentTime,k=listening()?.62:1,m=step(Math.min(c,14));
  hiss(t,.05,.42*k,3400,{q:.7});hiss(t+.015,.11,.2*k,1500,{q:.8,to:500});
  tone(45,t,.12,.5*k,{type:'sine',to:29});
  tone(m,t,.15,.24*k);tone(m+12,t,.07,.09*k,{type:'sine'});
  if(!listening())tone(m+7,t+.05,.2,.1,{type:'sine',wet:1})},
 streak(c){const t=A.currentTime,k=listening()?.45:1;[0,1,2,3].forEach(i=>tone(84+SC[i]+(c>=20?5:0),t+.05+i*.045,.12,.16*k,{type:'sine',wet:!listening()}))},
 level(){const t=A.currentTime,k=listening()?.45:1;[72,76,79,84,88].forEach((m,i)=>tone(m,t+.06+i*.05,.16,.2*k,{type:'square',wet:!listening()}));hiss(t+.05,.3,.08*k,3000,{to:9000})},
 no(){const t=A.currentTime;tone(50,t,.18,.3,{type:'sawtooth',to:43});tone(51.4,t,.18,.2,{type:'square',to:44})},
 /* 「沒聽清楚」要用很高的短音：低的音像人聲，漏進麥克風又被判成沒聽清楚，會自己一直響下去 */
 huh(){const t=A.currentTime;tone(105,t,.035,.13,{type:'sine'});tone(101,t+.07,.05,.13,{type:'sine'})},
 tick(u){const t=A.currentTime,k=listening()?.5:1;tone(u?96:91,t,.035,.22*k,{type:'square'})},
 star(i){const t=A.currentTime;tone(76+i*4,t,.35,.24,{wet:1});tone(88+i*4,t,.25,.12,{type:'sine',wet:1});hiss(t,.12,.07,7000)},
 win(){const t=A.currentTime;[[60,0],[64,.11],[67,.22],[72,.33],[67,.47],[72,.58],[76,.58],[79,.58]].forEach(([m,d])=>{tone(m,t+d,d>.5?.8:.2,.2,{type:'square',wet:1});tone(m-12,t+d,.2,.16)});roar(t+.62,.6)},
 lose(){const t=A.currentTime;[[67,0],[63,.15],[60,.3],[55,.45]].forEach(([m,d])=>tone(m,t+d,d>.4?.6:.2,.22,{wet:1}));tone(36,t+.45,.5,.35,{type:'sine',to:28})},
 roar(){roar(A.currentTime,.55)}};
/* 怪獸吼聲：鋸齒波＋雜訊過兩個共振峰。像人聲，所以只在麥克風關著的時候用 */
function roar(t,len){if(listening())return;const g=A.createGain(),f1=A.createBiquadFilter(),f2=A.createBiquadFilter();f1.type=f2.type='bandpass';f1.Q.value=3;f2.Q.value=5;
 f1.frequency.setValueAtTime(320,t);f1.frequency.linearRampToValueAtTime(820,t+len*.35);f1.frequency.linearRampToValueAtTime(300,t+len);f2.frequency.setValueAtTime(900,t);f2.frequency.linearRampToValueAtTime(1500,t+len*.35);f2.frequency.linearRampToValueAtTime(700,t+len);
 g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(2,t+.06);g.gain.exponentialRampToValueAtTime(.001,t+len);f1.connect(g);f2.connect(g);g.connect(sfx);g.connect(rev);
 for(const [h,v] of [[0,.5],[.4,.4],[-12,.4]]){const o=A.createOscillator(),q=A.createGain(),l=A.createOscillator(),lg=A.createGain();o.type='sawtooth';o.frequency.setValueAtTime(hz(43+h),t);o.frequency.linearRampToValueAtTime(hz(50+h),t+len*.3);o.frequency.linearRampToValueAtTime(hz(37+h),t+len);l.frequency.value=27;lg.gain.value=14;l.connect(lg);lg.connect(o.frequency);q.gain.value=v;o.connect(q);q.connect(f1);q.connect(f2);o.start(t);l.start(t);o.stop(t+len);l.stop(t+len)}
 hiss(t,len,.12,700,{q:.6,bus:f1})}
function play(n,...a){if(!on||!audio())return;try{FX[n](...a)}catch(e){console.warn('fx',e)}}
/* ---------- 配樂：首頁和結束畫面放輕鬆版；點按模式放快版，愈久愈快。用麥克風時一律停掉 ---------- */
const CH=[[45,57,60,64],[41,57,60,65],[48,55,60,64],[43,55,59,62]],ML=[76,-1,79,-1,81,79,-1,76,-1,74,76,-1,72,-1,-1,-1,76,-1,79,-1,84,81,-1,79,-1,76,74,-1,76,-1,-1,-1];
let song='',nx=0,st=0,mt=0;
function music(k){if(song===k)return;song=k;if(!A||!on){return}const t=A.currentTime;mus.gain.cancelScheduledValues(t);mus.gain.setTargetAtTime(k?(k==='run'?1:.95):0,t,k?.25:.03);if(k){nx=t+.08;st=0;clearInterval(mt);mt=setInterval(sched,60)}else{clearInterval(mt);mt=0}}
function sched(){if(!song||!A||document.hidden)return;if(nx<A.currentTime)nx=A.currentTime+.05;
 while(nx<A.currentTime+.2){const run=song==='run',bpm=run?Math.min(168,122+(G&&G.running?G.count*1.1:0)):96,d=60/bpm/4,i=st%16,bar=(st>>4)%4,c=CH[bar],t=nx+(i%2&&!run?d*.16:0);
  if(i%8===0||(run&&i%4===0)){tone(38,t,.13,.55,{type:'sine',to:26,bus:mus})}
  if(i%8===4)hiss(t,.09,.22,1900,{q:.6,bus:mus});
  if(i%2===0||run)hiss(t,.025,i%4===2?.12:.06,8500,{type:'highpass',bus:mus});
  if([0,3,6,10,14].includes(i))tone(c[0]-(c[0]>46?12:0),t,.2,.34,{bus:mus});
  if(i%4===2)for(const m of c.slice(1))tone(m,t,.13,.085,{bus:mus,wet:1});
  const m=ML[(st%32)];if(m>0&&(st>>6)%2===0||m>0&&run)tone(m-(run?0:12),t,.24,.12,{type:run?'square':'triangle',bus:mus,wet:1});
  if((st>>6)%2===1&&!run&&i%4===0)tone(c[1+(i/4)%3]+12,t,.4,.1,{type:'sine',bus:mus,wet:1});
  nx+=d;st++}}
function setOn(v){on=v;S.set('snd',v?1:0);if(audio())out.gain.setTargetAtTime(v?1:0,A.currentTime,.02);const k=song;song='';music('');if(v)music(k||scene());drawSnd()}
function scene(){const id=(document.querySelector('.screen.on')||{}).id;return id==='game'?(G&&G.running&&TAP?'run':''):id==='lhost'?'':'menu'}
document.addEventListener('visibilitychange',()=>{if(!A)return;if(document.hidden)A.suspend().catch(()=>{});else A.resume().catch(()=>{})});
/* 瀏覽器規定要先有一次點擊才能出聲 */
addEventListener('pointerdown',e=>{if(!on||!audio())return;if(!mt&&scene()){song='';music(scene())}},{capture:true});
document.addEventListener('click',e=>{const b=e.target.closest('button,summary');if(b&&!b.closest('.fxtap,.fxb')&&b.id!=='startBtn'&&b.id!=='tapBtn')play('tap')},true);
/* ---------- 聲音開關 ---------- */
const SB=[];function drawSnd(){for(const b of SB){b.classList.toggle('off',!on);b.setAttribute('aria-pressed',on);b.setAttribute('aria-label',L('聲音','Sound'))}}
function sndBtn(){const b=document.createElement('button');b.className='fxb';b.innerHTML='<svg viewBox="0 0 24 24"><path d="M4 9.5v5h3.5L12 18.5v-13L7.500 9.500z" fill="currentColor"/><path class="w" d="M15.500 9a4.200 4.200 0 0 1 0 6M18 6.500a8 8 0 0 1 0 11"/><path class="m" d="M16 9.500l5 5m0-5l-5 5"/></svg>';b.onclick=()=>{setOn(!on);if(on)play('tap')};SB.push(b);return b}
$('#mic').before(sndBtn());$('.urow').appendChild(sndBtn());
/* ---------- 怪獸 ---------- */
function critter(cls){const h=document.createElement('div');h.innerHTML='<svg class="critter '+(cls||'')+'" viewBox="0 0 200 150" aria-hidden="true"><g class="all">'
 +'<g class="t2"><path class="dk" d="M58 44l-9-25 24 13zM88 31L92 4l16 25zM125 32l24-14-8 26z"/></g>'
 +'<g class="t1"><path class="hn" d="M46 66C22 62 11 42 15 18c10 17 24 24 45 25zM154 66c24-4 35-24 31-48-10 17-24 24-45 25z"/></g>'
 +'<path class="bd" d="M28 150C22 78 52 30 100 30s78 48 72 120z"/><path class="dk" d="M36 118l15-7-14-6zM39 96l15-3-11-9zM164 118l-15-7 14-6zM161 96l-15-3 11-9z"/>'
 +'<g class="t3"><path d="M66 36L60 6l20 13L100 0l20 19 20-13-6 30z" fill="#ffd60a"/><circle cx="100" cy="24" r="5" fill="#ff3d5a"/></g>'
 +'<g class="eye"><circle cx="76" cy="68" r="17" fill="#fff"/><circle cx="124" cy="68" r="17" fill="#fff"/><g class="pu"><circle cx="78" cy="70" r="8" fill="#1b1a12"/><circle cx="122" cy="70" r="8" fill="#1b1a12"/><circle cx="81" cy="66" r="3" fill="#fff"/><circle cx="125" cy="66" r="3" fill="#fff"/></g></g>'
 +'<path class="mo" d=""/><path class="tg" d=""/><path class="tt" d=""/>'
 +'<path class="bd" d="M20 150v-13c0-13 26-13 26 0v13zM154 150v-13c0-13 26-13 26 0v13z"/><path class="hn" d="M23 142l4 8h-7zM32 141l4 9h-8zM41 142l3 8h-7zM159 142l4 8h-7zM168 141l4 9h-8zM177 142l3 8h-7z"/></g></svg>';
 const s=h.firstChild,q=x=>s.querySelector(x);
 s.jaw=v=>{const o=4+v*42,y=96;q('.mo').setAttribute('d',`M58 ${y}Q100 ${y+8} 142 ${y}Q140 ${y+o+6} 100 ${y+o+8}Q60 ${y+o+6} 58 ${y}Z`);q('.tg').setAttribute('d',v>.15?`M78 ${y+o+1}Q100 ${y+o*.55} 122 ${y+o+1}Q100 ${y+o+8} 78 ${y+o+1}Z`:'');q('.tt').setAttribute('d',`M68 ${y+2}l6 ${6+v*8} 7-${5+v*7}zM119 ${y+3}l7 ${5+v*8} 6-${6+v*7}z`)};
 s.look=(x,y)=>q('.pu').setAttribute('transform',`translate(${x} ${y})`);s.lv=n=>{for(let i=0;i<4;i++)s.classList.toggle('l'+i,i===n)};s.jaw(.12);return s}
const B=critter();$('#brick').appendChild(B);
const LV_=[10,20,40],lvOf=n=>LV_.filter(x=>n>=x).length;
/* 首頁的怪獸：顯示玩過的最高等級，眼睛跟著手指或滑鼠 */
const H=critter(),hw=document.createElement('div');hw.className='fxlogo';$('.logo').prepend(hw);hw.appendChild(H);H.lv(S.get('fxlv',0));
addEventListener('pointermove',e=>{const r=H.getBoundingClientRect();if(r.width)H.look(Math.max(-6,Math.min(6,(e.clientX-r.x-r.width/2)/60)),Math.max(-5,Math.min(5,(e.clientY-r.y-r.height/2)/60)))},{passive:true});
{const I={1:'<path d="M4 17V8l-2 1.500M8 7h4v5H8v5h4M16 7h4v10h-4m0-5h4"/>',4:'<circle cx="12" cy="13.500" r="7.500"/><path d="M12 9.500v4l3 2M9.500 2.500h5"/>',2:'<path d="M13 2L5 13.500h6L10 22l8.500-12H12z" fill="currentColor"/>'};
 for(const k in I){const e=document.querySelector('.mcard>.mode[data-m="'+k+'"] .ic');if(e)e.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round">'+I[k]+'</svg>'}}
/* 嘴巴跟著真正的音量開合；念對時咬一口 */
let jaw=.12,want=0,anE=null,an=null,buf=null,lastTick=0;
function loop(){requestAnimationFrame(loop);if(document.hidden||!G||!$('#game').classList.contains('on'))return;waiting();
 let v=0;if(E&&E.on&&E.src){if(anE!==E){anE=E;try{an=E.ctx.createAnalyser();an.fftSize=512;buf=new Float32Array(512);E.src.connect(an)}catch(e){an=null}}
  if(an){an.getFloatTimeDomainData(buf);let e=0;for(const x of buf)e+=x*x;v=Math.min(1,Math.sqrt(e/512)*7)}}
 want=Math.max(want*.86,v);jaw+=((G.running?want:.12)-jaw)*.4;B.jaw(Math.max(.04,jaw));
 const left=G.running&&G.deadline?G.deadline-Date.now():1e9,low=left<2200&&left>0&&(SP||mode===2)&&(TAP||SP||G.earOn||rec);$('#tbar').classList.toggle('low',low);
 if(low&&Date.now()-lastTick>(left<1100?230:460)){lastTick=Date.now();play('tick',left<1100)}}
requestAnimationFrame(loop);
/* ---------- 闖關（Crown Run）：一局五關，邊玩邊學會所有玩法，最後一關全部混在一起。成績分開記，不進世界榜 ---------- */
let fitT=0,Q=null;const STG=[['num',6],['arr',6],['fl',8],['st',8],['mix',10]],QB=[2500,2400,2300,2100,1700],QN=STG.reduce((a,x)=>a+x[1],0),GLOW=['#17606a','#1f5796','#6a379c','#98304f','#9a6512'];
const QT=()=>zh()?['念出數字','念出箭頭方向','只念「中間」的箭頭','念「顏色」，不要念字','全部混在一起！']:['Say the number','Say the direction','Only the MIDDLE arrow','Say the COLOR, not the word','Everything at once!'];
const say1=()=>TAP?QT()[Q.i].replace(/^Say/,'Tap').replace(/念/g,'點'):QT()[Q.i];
const qdone=()=>STG.slice(0,Q.i).reduce((a,x)=>a+x[1],0)+Q.k;
const _rnd=rnd;rnd=function(){if(!Q)return _rnd();const any=a=>a[Math.random()*a.length|0];let k=STG[Q.i][0];if(k==='mix')k=any(['num','arr','fl','st'].filter(x=>x!==Q.last));Q.last=k;
 const P=k==='num'?ITEMS.slice(1,10):k==='st'?CD:FD;let n;do n=any(P);while(G&&n===G.exp);
 SM=k==='fl'||k==='st'?k:'';if(SM==='fl')FLF=Math.random()<.3?n:any(FD);if(SM==='st')STW=any(CD.filter(x=>x!==n));
 $('#bn').classList.toggle('fl',SM==='fl');$('#brick').classList.toggle('st',SM==='st');$('#bn').style.color='';return n};
const _bonus=bonus;bonus=()=>Q?QB[Q.i]:_bonus();
const _go=go;go=function(m,sub){Q=null;_go(m,sub)};
function quest(){SP=null;SM='';mode=2;Q={i:0,k:0};newGame()}
const qb=document.createElement('div');qb.id='fxq';qb.innerHTML=STG.map(()=>'<i><u></u></i>').join('');$('#game .bar').after(qb);
function drawQ(){qb.hidden=!Q;if(!Q){return}[...qb.children].forEach((e,i)=>{e.firstChild.style.width=(i<Q.i?100:i>Q.i?0:Q.k/STG[i][1]*100)+'%'})}
function rule(){$('#hint').className='hint';$('#hint').textContent=say1()}
function card(){document.querySelectorAll('.fxcard,.fxpop').forEach(x=>x.remove());const e=document.createElement('div');e.className='fxcard';const b=document.createElement('b'),c=document.createElement('span');b.textContent=L('第 '+(Q.i+1)+' 關','STAGE '+(Q.i+1));c.textContent=say1();e.append(b,c);$('.stage').appendChild(e);setTimeout(()=>e.remove(),1900)}
function glow(){document.documentElement.style.setProperty('--gl',GLOW[Q?Q.i:lvOf(G?G.count:0)+0])}
/* 觀眾：打碎愈多磚，兩旁愈多小怪獸跑來看，每碎一塊就跳一下（電腦版才有空間） */
const crowd=document.createElement('div');crowd.id='fxcrowd';for(let i=0;i<8;i++){const c=critter();c.lv(i%3===2?1:0);c.style.setProperty('--h',[150,40,220,90,280,20,190,60][i]+'deg');c.style.setProperty('--d',(i%4)*45+'ms');crowd.appendChild(c)}$('#game').appendChild(crowd);
function cheer(){const n=Math.min(8,Math.floor(G.count/3));[...crowd.children].forEach((c,i)=>{const o=[3,4,2,5,1,6,0,7].indexOf(i)<n;c.classList.toggle('in',o)});if(!calm)again(crowd,'hop')}
/* ---------- 連擊與跳字 ---------- */
let combo=0,top=0;const cb=document.createElement('div');cb.id='fxcombo';cb.hidden=true;$('#brick').appendChild(cb);
function pop(x,g){if(document.querySelector('.fxcard'))return;document.querySelectorAll('.fxpop').forEach(x=>x.remove());const e=document.createElement('div');e.className='fxpop'+(g?' g':'');e.textContent=x;$('.stage').appendChild(e);setTimeout(()=>e.remove(),950)}
const again=(e,c)=>{e.classList.remove(c);void e.getBoundingClientRect();e.classList.add(c)};
function broke(){combo=0;cb.hidden=true}
const CHEER=()=>zh()?['好耶！','厲害！','太強了！','停不下來！']:['NICE!','GREAT!','AWESOME!','UNSTOPPABLE!'];
const LVN=()=>zh()?['','長角了！','長刺了！','怪獸王！']:['','HORNS!','SPIKES!','CROWNED!'];
const _good=good;good=function(){const g=G,n=g.count;let adv=false,won=false;if(Q&&++Q.k>=STG[Q.i][1]){if(Q.i===STG.length-1)won=true;else{Q.i++;Q.k=0;adv=true}}_good();if(g.count===n)return;combo++;top=Math.max(top,combo);want=1;if(!calm)again(B,'slam');
 play('hit',combo-1);cb.textContent='×'+combo;cb.hidden=combo<3;again(cb,'b');glow();cheer();if(Q){drawQ();if(won){Q.won=true;finish('done');return}rule();if(adv){card();play('level');g.deadline=Date.now()+S_MAX+1200;if(TAP)deal();const b=lvOf(g.count);B.lv(b);if(b>S.get('fxlv',0))S.set('fxlv',b);return}}
 const a=lvOf(n),b=lvOf(g.count);if(b>a){B.lv(b);pop(LVN()[b],1);play('level');if(b>S.get('fxlv',0))S.set('fxlv',b)}
 else if(combo%5===0){pop(CHEER()[Math.min(3,combo/5-1)]);play('streak',combo);if(!calm)again($('#game'),'shk')}
 if(TAP&&G===g&&g.running)deal()};
const _un=unclear;unclear=function(){broke();G.bad=(G.bad||0)+1;play('huh');_un()};
const _miss=miss;miss=function(h){broke();G.bad=(G.bad||0)+1;play('huh');return _miss(h)};
/* 小耳朵聽不清時不會呼叫 unclear()，只改提示字，所以看提示字 */
new MutationObserver(()=>{if(G&&G.running&&combo&&$('#hint').textContent===t('unclear')){broke();play('huh')}}).observe($('#hint'),{childList:true});
/* ---------- 點按模式：沒有麥克風、在圖書館、或麥克風被擋住也能玩。成績分開記，不進世界榜 ---------- */
let TAP=false;const tb=document.createElement('button');tb.className='ghost';tb.id='tapBtn';
const go_=document.createElement('div');go_.className='fxgo';$('#startBtn').before(go_);go_.append($('#startBtn'),tb);
const pads=document.createElement('div');pads.className='fxtap';go_.before(pads);
const _bk=bk;bk=()=>(Q?'best_quest':_bk())+(TAP?'_tap':'');
function shuffle(a){for(let i=a.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}return a}
function face(x){return typeof x==='number'?x.toLocaleString('en-US'):SM==='fl'?FA[x]:SM==='st'?ILAB[lang][x]:label(x)}
function deal(){let a;const x=G.exp;
 if(SM==='fl')a=['left','up','down','right'];else if(SM==='st')a=CD.slice();
 else if(mode===2)a=shuffle([x].concat(shuffle(ITEMS.filter(i=>i!==x&&/^\d$/.test(i)===/^\d$/.test(x))).slice(0,3)));
 else{const c=new Set(),s=SP?SP.step:1;for(const y of shuffle([x+s,x-s,x+10*s,x-10*s,x+2*s,x+1,x-1]))if(y>0&&y!==x&&c.size<3)c.add(y);for(let y=x+3;c.size<3;y++)c.add(y);a=shuffle([x].concat([...c]))}
 pads.innerHTML='';for(const y of a){const b=document.createElement('button');b.textContent=face(y);if(String(face(y)).length>4)b.className='w';b.dataset.v=y;pads.appendChild(b)}}
function pick(v,b){if(!G||!G.running||!TAP)return;if(String(G.exp)===String(v)){good();return}
 broke();play('no');if(b){again(b,'no');setTimeout(()=>b.classList.remove('no'),250)}again($('#brick'),'wrong');setTimeout(()=>$('#brick').classList.remove('wrong'),400);
 if(mode===2){G.deadline-=1000;G.last=String(face(isNaN(v)?v:+v));pop(L('−1 秒','−1s'))}}
pads.addEventListener('pointerdown',e=>{const b=e.target.closest('button');if(b){e.preventDefault();pick(b.dataset.v,b)}});
pads.addEventListener('click',e=>{if(e.detail===0){const b=e.target.closest('button');if(b)pick(b.dataset.v,b)}});
let typed='';addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey||/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)||!$('#game').classList.contains('on')||$('#fbm').classList.contains('on'))return;
 if(!G.running){if((e.key===' '||e.key==='Enter')&&e.target.tagName!=='BUTTON'){e.preventDefault();$('#startBtn').onclick()}return}
 if(!TAP||e.repeat)return;const k=e.key.toLowerCase(),AR={arrowup:'up',arrowdown:'down',arrowleft:'left',arrowright:'right'},LT=SM==='st'?{r:'red',b:'blue',g:'green',y:'yellow'}:{n:'north',s:'south',e:'east',w:'west'};
 if(AR[k]&&mode===2&&SM!=='st'){e.preventDefault();pick(AR[k])}else if(LT[k]&&mode===2&&SM!=='fl')pick(LT[k]);
 else if(/^\d$/.test(k)){if(mode===2){if(!SM)pick(k);return}typed+=k;const w=String(G.exp);if(typed===w){typed='';pick(w)}else if(!w.startsWith(typed)){typed='';pick(-1)}}});
/* 點按比開口念慢，衝刺時間加倍 */
let pref=0;/* 1＝上次用點的，大按鈕就變成「點」 */
/* 已經念對過才改用點的：不重來，從目前的進度接著玩，時間補滿。衝刺的時間規則不同，重新開始 */
const TI=()=>L('👆 聽不清楚？改用點的','👆 Not hearing you? Tap instead');
function tapOn(){pref=1;TAP=true;stopRec();G.padOn=false;$('#pad').classList.remove('on');document.body.classList.add('tapping');tb.hidden=true;tb.classList.remove('hot');pads.classList.add('on');if(mode===2)G.deadline=Date.now()+S_MAX;$('#hint').className='hint';$('#hint').textContent=Q?say1():L('點對的那一個，接著玩','Tap the match and keep going');deal();music('run')}
function tapGo(){if(G&&G.running&&!TAP&&!SP&&G.count&&mode!==3){tapOn();return}pref=1;if(G&&G.running){G.running=false;G.over=true;stopRec()}TAP=true;fresh(true);begin()}
function micGo(){pref=0;TAP=false;if(SP)SP=SPS[SP.id];begin()}
function labels(){$('#startBtn').textContent=pref&&mode!==3?L('👆 點這裡開始','👆 Tap to play'):t('tap');tb.textContent=pref?L('🎤 改用聲音玩','🎤 Play with my voice'):L('👆 沒有麥克風？用點的玩','👆 No mic? Tap to play')}
/* 按了開始卻沒聲音：可能沒按「允許」、麥克風靜音，或還不知道要大聲念。時間先不走，過幾秒教怎麼辦 */
function waiting(){if(G.running&&!TAP&&mode!==3&&G.count){if(G.hc!==G.count){G.hc=G.count;G.ht=Date.now();G.bad=0;tb.classList.remove('hot')}else if(G.bad>1||Date.now()-G.ht>3500)tb.classList.add('hot')}
 if(!G.running||TAP||mode===3||G.count||G.padOn||SP&&G.deadline)return;const n=Date.now();if(!G.w0)G.w0=n;
 if(mode===2&&(G.earOn||rec)){G.t0=n;G.deadline=n+S_START}
 const ask=!!E&&!E.on,w=n-G.w0;if(!ask&&G.ask){G.w0=n;G.ask=0;G.help=0;tb.classList.remove('hot');if(Q)rule();return}
 if(ask)G.ask=1;if(!G.help&&w>(ask?2500:6500)){G.help=1;tb.classList.add('hot');$('#hint').className='hint warn';$('#hint').textContent=ask?L('請在瀏覽器跳出的視窗按「允許」麥克風','Choose “Allow” when the browser asks for your microphone'):L('還沒聽到你的聲音，靠近一點、大聲念出來','I can’t hear you yet. Come closer and say it louder')}}
function fresh(k){if(SP&&SPS[SP.id])SP=k?Object.assign({},SPS[SP.id],{sec:SPS[SP.id].sec*2,min:0}):SPS[SP.id];newGame()}
const _begin=begin;begin=function(){if(!G||G.running)return;audio();const auto=G.useKb&&!TAP&&mode!==3;if(auto)TAP=true;if(TAP&&mode!==3){G.useKb=false;typed=''}
 combo=top=0;music('');play('go');_begin();$('#game').classList.add('fxrun');tb.hidden=TAP||mode===3;tb.classList.remove('hot');tb.textContent=TI();document.body.classList.toggle('tapping',TAP);
 if(Q&&!TAP)card();if(TAP&&mode!==3){pads.classList.add('on');if(Q)card();$('#hint').textContent=Q?say1():auto?L('這個瀏覽器聽不到麥克風，改成用點的','This browser has no mic support, so tap instead'):SM?t(SM+'Hint').replace(/^Say/,'Tap').replace(/念/g,'點'):L('點對的那一個，也可以用鍵盤','Tap the match, or use your keyboard');deal();music('run')}};
$('#startBtn').onclick=()=>pref&&mode!==3?tapGo():micGo();tb.onclick=()=>pref&&!G.running?micGo():tapGo();
const _sr=startRec;startRec=function(){if(TAP&&mode!==3)return;_sr()};
/* 麥克風被擋或不支援：以前是死路，現在直接換成點按模式 */
const _nv=noVoice;noVoice=function(){if(mode===3){_nv();return}if(window.VB)VB.fun('kb');stopRec();const no=$('#hint').textContent===t('denied');pref=1;TAP=true;fresh(true);$('#hint').textContent=no?L('麥克風沒開。用點的也能玩，或按網址列旁邊的圖示允許麥克風','Microphone is off. Tap to play, or allow it next to the address bar'):L('找不到麥克風，用點的也能玩','No microphone found. You can play by tapping');$('#hint').className='hint warn'};
/* 電腦根本沒接麥克風：原本會改叫瀏覽器辨識，那也沒聲音，6 秒後就莫名輸掉 */
const _ss=startSR;startSR=function(){if(/NotFound|NotReadable|Overconstrained|no mic api/.test(earWhy)){earBad=false;earWhy='';noVoice();return}_ss();if(rec){const o=rec.onerror;rec.onerror=e=>{if(e.error==='audio-capture')noVoice();else o(e)}}};
const _ng=newGame;newGame=function(){if(mode!==2)Q=null;if(Q)Q={i:0,k:0};_ng();drawQ();glow();[...crowd.children].forEach(c=>c.classList.remove('in'));broke();B.lv(0);B.classList.remove('sad');$('#game').classList.remove('fxrun');$('#game').classList.toggle('fxs2',mode===2);pads.classList.remove('on');document.body.classList.remove('tapping');
 labels();tb.hidden=mode===3;tb.classList.remove('hot');if(Q)$('#hint').textContent=L('五關，一條命。時間歸零前，念出磚塊上的東西','5 stages, one time bar. Say what is on the brick before it runs out');music('')};
const _ps=plSend;plSend=w=>{if(!TAP&&!Q)_ps(w)};
/* 網頁裡的排行榜模組晚一點才載入，載入後把點按模式的成績擋在外面 */
addEventListener('load',()=>{const V=window.VB;if(!V)return;for(const k of ['saveX','saveSmash','saveRun','dau']){const f=V[k];V[k]=(...a)=>{if(!TAP&&!(Q&&k!=='dau'))return f(...a)}}const x=V.xOf;V.xOf=k=>TAP?S.get('fxt_'+k,null):x(k)});
/* ---------- 結束：星星、差多少、彩帶 ---------- */
const E0=document.createElement('div');E0.className='fxend';const EB=critter(),SR_=document.createElement('div');SR_.className='fxstars';E0.append(EB,SR_);$('#endTitle').before(E0);
const EN=document.createElement('div');EN.className='fxnext';$('#cheer').before(EN);
const ta=document.createElement('button');ta.id='tapEnd';ta.className='ghost';ta.hidden=true;ta.onclick=()=>{$('#again').click();if(!G.running)tapGo()};$('#again').after(ta);
/* 結束畫面分兩塊：左邊成績、右邊下一步，「再來一局」一定在第一眼看得到的地方 */
{const box=(c,...k)=>{const d=document.createElement('div');d.className=c;d.append(...k);return d},b=box('fxbtns',$('#again'),ta,$('#home2'),$('#board2'),$('#goRooms'),$('#invEnd'),$('#end .fbopen'));
 const r=$('#end .result'),l=box('fxl',E0,$('#endTitle'),$('#endScore')),q=box('fxr',$('#end .cards'),EN,$('#cheer'),b,$('#m1res'),$('#eHeard'));r.append(l,q)}
const STAR='<svg viewBox="0 0 24 24"><path d="M12 1.500l3.200 6.900 7.500.9-5.500 5.200 1.400 7.400L12 18.200l-6.600 3.700 1.400-7.400L1.300 9.300l7.500-.9z"/></svg>';
let R=null,tm=[];
const _fin=finish;finish=function(why){const g=G;if(!g||g.over)return;const el=Date.now()-g.t0,prev=S.get(bk(),0),k=g.count;let s=0,next='';
 if(Q){s=Q.won?3:Q.i>=3?2:Q.i>=1?1:0;next=Q.won?L('五關全過！再快一點看看','All 5 stages cleared. Can you do it faster?'):L('還差 '+(QN-qdone())+' 塊磚就全破',(QN-qdone())+' bricks from the crown')}
 else if(mode===2){const v=(g.snap?g.snap.sec:el/1000),T=[15,30,50];s=T.filter(x=>v>=x).length;if(s<3)next=L('再撐 '+Math.ceil(T[s]-v)+' 秒，多一顆星',Math.ceil(T[s]-v)+'s more for the next star')}
 else if(SP){const v=why==='done'&&g.spT0?(Date.now()-g.spT0)/1000:null,T=[SP.sec,SP.sec*.85,SP.sec*.7];if(v!=null){s=T.filter(x=>v<=x).length||1;if(s<3)next=L('快到 '+T[s].toFixed(1)+' 秒，多一顆星','Beat '+T[s].toFixed(1)+'s for the next star');if(TAP){const o=S.get('fxt_'+SP.id,null);if(o==null||v<o)S.set('fxt_'+SP.id,Math.round(v*10)/10)}}else next=L('還差 '+Math.round((SP.to-g.exp)/SP.step+1)+' 個就完成',Math.round((SP.to-g.exp)/SP.step+1)+' to go. So close!')}
 else{const T=mode===3?[5,15,30]:[20,50,100];s=T.filter(x=>k>=x).length;if(s<3)next=L('再念 '+(T[s]-k)+' 個，多一顆星',(T[s]-k)+' more for the next star')}
 R={s,next,lv:Q&&Q.won?3:lvOf(k),best:k>prev&&k>0,tap:TAP,m3:mode===3,q:Q&&{won:Q.won,i:Q.i,n:qdone(),sec:el/1000}};music('');if(g.running)B.classList.toggle('sad',!s);_fin(why)};
function confetti(){if(calm)return;for(let i=0;i<46;i++){const c=document.createElement('i');c.className='conf';c.style.cssText='left:'+Math.random()*100+'vw;background:'+['#ffd60a','#ff3d5a','#7be0b5','#a24bff','#fff'][i%5]+';animation-duration:'+(1.6+Math.random()*1.600)+'s;animation-delay:'+Math.random()*.5+'s;--x:'+(Math.random()*160-80)+'px;--r:'+(Math.random()*1400-700)+'deg';document.body.appendChild(c);setTimeout(()=>c.remove(),3900)}}
const _show=show;show=function(id){_show(id);tm.forEach(clearTimeout);tm=[];if(id==='home')H.lv(S.get('fxlv',0));
 if(id==='end'&&R){ta.hidden=R.tap||R.m3||(R.q?R.q.won:R.s>1);ta.textContent=L('👆 改用點的玩','👆 Play by tapping');EB.lv(R.lv);EB.jaw(R.s?.75:.05);EB.classList.toggle('sad',!R.s);EN.textContent=R.next;SR_.innerHTML=STAR+STAR+STAR;
  if(R.q){const q=R.q;$('#endTitle').textContent=q.won?L('怪獸王誕生！','THE CROWN IS YOURS!'):L('闖到第 '+(q.i+1)+' 關','You reached stage '+(q.i+1));$('#endScore').textContent=q.won?t('secBig',{n:q.sec.toFixed(1)}):q.n+' / '+QN;if(q.won)S.set('fxlv',3)}
  if(R.tap||R.q){$('#eHeard').textContent='';if($('#m1res'))$('#m1res').innerHTML=''}
  const big=R.s>=2||(R.best&&R.s);play(big?'win':R.s?'go':'lose');
  [...SR_.children].slice(0,R.s).forEach((e,i)=>tm.push(setTimeout(()=>{e.classList.add('on');play('star',i)},(big?900:350)+i*260)));
  if(big)confetti();tm.push(setTimeout(()=>{if($('#end').classList.contains('on'))music('menu')},big?2600:1500));R=null}
 else if(id!=='end')music(scene())};
document.addEventListener('keydown',e=>{if($('#end').classList.contains('on')&&e.key==='Enter'&&e.target.tagName!=='BUTTON'&&!$('#fbm').classList.contains('on'))$('#again').click()});
/* 切換語言時，自己加的字也要跟著換 */
const _al=applyLang;applyLang=function(){_al();drawSnd();labels();pb.lastChild.textContent=L('開始闖關','Play');pb.nextSibling.textContent=PS();moreT();setOff()};
/* 首頁大按鈕：第一次來的人不用先看懂九個小模式 */
const PS=()=>L('五關・約一分鐘・用聲音或用點的都能玩','5 stages · about a minute · voice or tap');
const pw=document.createElement('div');pw.className='fxplay';pw.innerHTML='<button id="fxPlay"><svg viewBox="0 0 24 24"><path d="M6 3.500v17l14-8.500z"/></svg><span></span></button><small></small>';const pb=pw.firstChild;pb.lastChild.textContent=L('開始闖關','Play');pb.nextSibling.textContent=PS();$('#who').before(pw);pb.onclick=quest;
/* ---------- 首頁兩層（Bin 12/29 選的）：第一層只有主打的五關闖關，其他玩法收在第二層 ----------
   OFF：還沒測到沒問題的模式先收起來（按鈕的 data-s，或 'world'、'live'），程式不刪，?l= 和房間連結照樣能開。
   中文 100 萬：真人連續念會卡。1→30：念太快常漏。全世界一起數、直播：沒有用真的伺服器和多個人測過。 */
const OFF=window.VB_MORE?{}:{zh:['c1','sp30','world','live'],en:['sp30','world','live']};
const mo=document.createElement('button');mo.id='fxMore';mo.className='ghost';pw.after(mo);
const bh=document.createElement('button');bh.id='fxBack';$('#home').prepend(bh);
const L2=on=>{$('#home').classList.toggle('l2',on);fitSoon()};
const moreT=()=>{mo.textContent=L('更多玩法','More modes');bh.textContent=L('‹ 更多玩法','‹ More modes');bh.setAttribute('aria-label',L('回首頁','Back to home'))};
mo.onclick=()=>L2(true);bh.onclick=()=>L2(false);moreT();
const cid=c=>c.id==='liveChip'?'live':c.dataset.m==='3'?'world':c.dataset.s,cards=[...document.querySelectorAll('#home .mcard')].map(m=>({m,c:[...m.querySelectorAll('.chip')],b:m.querySelector('.mode:not(.chip)')}));
function setOff(){const o=OFF[lang]||[];for(const {m,c} of cards){for(const x of c)x.classList.toggle('off',o.includes(cid(x)));m.classList.toggle('off',c.every(x=>x.classList.contains('off')))}document.body.classList.toggle('noworld',o.includes('world'))}
for(const {c,b} of cards)b.addEventListener('click',e=>{const on=c.filter(x=>!x.classList.contains('off'));if(on.length===c.length)return;e.stopImmediatePropagation();(on.find(x=>x.classList.contains('last'))||on[0]).click()},true);
setOff()
if(/[?&]l=run(?:&|$)/.test(location.search))quest();
T.en.tag='Your voice is the controller';T.zh.tag='用你的聲音打敗怪獸';applyLang();
if(window.VB_MORE){$('#home').classList.add('all');L2(true)}/* 檢查程式（qa/）用：兩層全部攤開，收起來的模式也打開 */
labels();drawSnd();
/* 從 ?l= 連結直接開關卡時，遊戲比這支程式早開好，這裡補上 */
if(G&&!G.running&&mode!==3&&!Q){newGame()}
window.__fx={play,music,get tap(){return TAP},get on(){return on},ctx:()=>A,roarOnly:()=>play('roar')};
/* ---------- 首頁和結束畫面一定塞進一個畫面，不捲動 ---------- */
function fit(){fitT=0;for(const id of ['home','end']){const e=$('#'+id);if(!e.classList.contains('on'))continue;const over=()=>e.scrollHeight>e.clientHeight+1;
 e.classList.remove('f1','f2','fit');e.style.removeProperty('--z');if(over())e.classList.add('f1');if(over())e.classList.add('f2');
 for(let z=.97;over()&&z>.5;z-=.03)e.style.setProperty('--z',z.toFixed(2));e.classList.toggle('fit',!over())}}
function fitSoon(){if(!fitT)fitT=requestAnimationFrame(fit)}
addEventListener('resize',fitSoon);addEventListener('orientationchange',()=>setTimeout(fitSoon,300));if(window.visualViewport)visualViewport.addEventListener('resize',fitSoon);if(document.fonts)document.fonts.ready.then(fitSoon);addEventListener('load',fitSoon);
for(const id of ['home','end'])new MutationObserver(m=>{if(m.some(x=>x.type!=='attributes'||(x.target.id===id&&x.attributeName==='class'&&/\bon\b/.test(x.oldValue||'')!==x.target.classList.contains('on'))||x.attributeName==='hidden'))fitSoon()}).observe($('#'+id),{subtree:true,childList:true,characterData:true,attributes:true,attributeOldValue:true,attributeFilter:['class','hidden']});
fit();
})();
