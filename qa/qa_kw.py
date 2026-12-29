# v29 耳朵 2 測試：python3 qa/qa_kw.py（在 repo 根目錄）。等 kw/ 模型載好後，把合成人聲當麥克風真的玩一局。VOICES=資料夾 可換成自己的錄音
from playwright.sync_api import Browser as _B
_nc=_B.new_context
def _more(self,**k):
    c=_nc(self,**k);c.add_init_script('window.VB_MORE=1');return c  # v35 首頁兩層：檢查時兩層攤開，收起來的模式也打開
_B.new_context=_more
from playwright.sync_api import sync_playwright
import os,threading,http.server,functools
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=os.getcwd()));threading.Thread(target=srv.serve_forever,daemon=True).start()
VD=os.environ.get('VOICES')
URL=f'http://127.0.0.1:{srv.server_port}/index.html?nt=1';ok=lambda n,c,d='':print('PASS' if c else 'FAIL','|',n,'|',d,flush=True)
MIC="""(()=>{window.__noSR=1;delete window.webkitSpeechRecognition;window.webkitSpeechRecognition=undefined;window.SpeechRecognition=undefined;
navigator.mediaDevices.getUserMedia=async()=>{const a=window.QA_=new AudioContext(),d=a.createMediaStreamDestination(),n=a.createBuffer(1,a.sampleRate*2,a.sampleRate),x=n.getChannelData(0);for(let i=0;i<x.length;i++)x[i]=(Math.random()*2-1)*.002;const s=a.createBufferSource();s.buffer=n;s.loop=true;s.connect(d);s.start();window.QD=d;
 window.QB=await a.decodeAudioData(await(await fetch('qa/voices.ogg')).arrayBuffer());window.QI=await(await fetch('qa/voices.json')).json();return d.stream}})();"""
RUN="""async([v,N,gap])=>{const w=ms=>new Promise(r=>setTimeout(r,ms)),res=[];for(let i=0;i<60&&!window.QI;i++)await w(100);await w(500);
 for(let i=0;i<N;i++){const e=__vb.state().exp,c=__vb.state().count;let k=0,ms=0,hit=false;while(k<4&&!hit&&__vb.state().running){k++;const q=QI[v+e];if(!q)return {res,miss:v+e};const s=QA_.createBufferSource();s.buffer=QB;s.connect(QD);s.start(0,q[0],q[1]+.03);const t=performance.now();while(performance.now()-t<q[1]*1000+1600){await w(15);if(__vb.state().count!==c){hit=true;ms=performance.now()-t-q[1]*1000;break}}}
  res.push([e,hit?k:-1,Math.round(ms)]);if(!__vb.state().running)break;await w(gap)}return {res}}"""
KM=[]
def summ(o):r=o['res'];h=[x for x in r if x[1]>0];l=sorted(x[2] for x in h);return len([x for x in r if x[1]==1]),len(h),len(r),(l[len(l)//2] if l else None),' '.join(f'{x[0]}:{x[1]}' for x in r)
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    def game(lang,chip):
        c=b.new_context(viewport={'width':390,'height':700},locale='zh-TW' if lang=='zh' else 'en-US');c.add_init_script(MIC);p=c.new_page();VD and [p.route('**/qa/voices.'+x,lambda r,q=None,x=x:r.fulfill(body=open(VD+'/voices.'+x,'rb').read())) for x in('ogg','json')];p.errs=[];p.on('pageerror',lambda e:p.errs.append(str(e)));p.on('console',lambda m:p.errs.append(m.text) if m.text.startswith(('ear','kw')) else 0);p.goto(URL);p.wait_for_function('()=>window.EAR&&EAR.ready&&KWok');p.click(f'#langSeg button[data-l="{lang}"]');p.click(f'.chip[data-s="{chip}"]');KM.append(p.evaluate('()=>KWms'));p.click('#startBtn');return p
    T=[0,0,0]
    for lang,v in (('zh','zf'),('zh','zk'),('en','ef'),('en','ek')):
        p=game(lang,'c1');f,h,n,ms,s=summ(p.evaluate(RUN,[v,20,250]));T[0]+=f;T[1]+=h;T[2]+=n;ok(f'count 1-20 {v}',n>=19 and h==n,f'一次就中 {f}/{n} 反應 {ms}ms | {s}');ok(f'no errors {v}',not p.errs,str(p.errs)[:200]);p.context.close()
    ok('first try >= 90%',T[0]/T[2]>=.9,f'{T[0]}/{T[2]}')
    # 安靜時不能自己往前跳
    p=game('zh','c1');p.wait_for_timeout(5000);ok('silence does nothing',p.evaluate('()=>__vb.state().count')==0 and p.evaluate('()=>!!(E&&E.on)'));
    p.context.close()
    # 念錯（該念 1，卻念別的數字）：門檻是偏寬的（小孩遊戲寧可放寬），這裡只擋「三局全部錯放」
    bad=0;PL="w=>{const q=QI[w],s=QA_.createBufferSource();s.buffer=QB;s.connect(QD);s.start(0,q[0],q[1]+.03)}"
    for lang,first,ws in (('zh','zf1',('zf5','zf9','zk7')),('en','ef1',('ef5','ef9','ek7'))):
        for w in ws:
            p=game(lang,'c1');p.wait_for_function('()=>window.QI');p.wait_for_timeout(800);p.evaluate(PL,first);p.wait_for_timeout(1400)
            if p.evaluate('()=>__vb.state().count')!=1:p.context.close();continue
            p.evaluate(PL,w);p.wait_for_timeout(1500);bad+=p.evaluate('()=>__vb.state().count')-1;p.context.close()
    ok('wrong number mostly rejected',bad<=2,f'{bad}/6 錯放')
    # 快速連著念
    for lang,v in (('zh','zf'),('en','ef')):
        p=game(lang,'sp20');p.wait_for_function('()=>window.QI');p.wait_for_timeout(500);p.evaluate("v=>{let t=QA_.currentTime+.1;for(let i=1;i<=20;i++){const q=QI[v+i],s=QA_.createBufferSource();s.buffer=QB;s.connect(QD);s.start(t,q[0],q[1]);t+=q[1]*.85}}",v);p.wait_for_timeout(14500);ok(f'sprint 1-20 continuous {v}',p.evaluate('()=>__vb.state().count')>=(20 if v=='zf' else 15),p.inner_text('#endTitle')+' '+p.inner_text('#endScore')+' count '+str(p.evaluate('()=>__vb.state().count')));p.context.close()
    for lang,v in (('zh','zf'),('en','ef')):
        for chip in('st','fl'):p=game(lang,chip);f,h,n,ms,s=summ(p.evaluate(RUN,[v,12,250]));ok(f'{chip} {v}',n==12 and h==12 and f>=9,f'一次就中 {f}/{n} 反應 {ms}ms | {s}');p.context.close()
    print('chunk ms',KM);b.close()
