# v22 直播模式測試：python3 qa/qa_live.py（在 repo 根目錄執行）。用假的 Firebase（同一個瀏覽器的分頁共用一個本機小資料庫）跑「主持人＋兩位觀眾＋OBS」整場
from playwright.sync_api import Browser as _B
_nc=_B.new_context
def _more(self,**k):
    c=_nc(self,**k);c.add_init_script('window.VB_MORE=1');return c  # v35 首頁兩層：檢查時兩層攤開，收起來的模式也打開
_B.new_context=_more
from playwright.sync_api import sync_playwright
import os,re,json,threading,http.server,functools
FAKE=re.search(r'FAKE_SR = """(.*?)"""',open('qa/qa_voicebeast.py',encoding='utf8').read(),re.S).group(1)
ST={"ver":0,"d":{}};LOCK=threading.Lock()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
    def do_POST(s):
        q=json.loads(s.rfile.read(int(s.headers['Content-Length'])))
        with LOCK:
            if q.get('p'):
                k=q['p'].split('/');c=ST['d']
                for x in k[:-1]:
                    if not isinstance(c.get(x),dict):c[x]={}
                    c=c[x]
                c.pop(k[-1],None)
                if q.get('v') is not None:c[k[-1]]=q['v']
                ST['ver']+=1
            o=json.dumps(ST).encode()
        s.send_response(200);s.send_header('Content-Length',str(len(o)));s.end_headers();s.wfile.write(o)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=os.getcwd()));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{srv.server_port}/index.html'
APP="export const initializeApp=()=>({}),getApp=()=>({});"
AUTH="""const id=sessionStorage.uid||(sessionStorage.uid='u'+Math.random().toString(36).slice(2,12));const a={currentUser:null,app:{}};export const getAuth=()=>a,onAuthStateChanged=(x,f)=>{setTimeout(()=>f(a.currentUser),0)},signInAnonymously=async()=>{a.currentUser={uid:id,isAnonymous:true}};export class GoogleAuthProvider{};export const signInWithPopup=async()=>{},signOut=async()=>{};"""
FS="""const z=()=>({});export const getFirestore=z,doc=z,collection=z,query=z,where=z,orderBy=z,limit=z,serverTimestamp=z,deleteField=z,increment=z;export const setDoc=async()=>{window.DAU=(window.DAU||0)+1},updateDoc=async()=>{},getDoc=async()=>({exists:()=>false,data:()=>null}),getDocs=async()=>({docs:[],forEach(){}}),getCountFromServer=async()=>({data:()=>({count:0})});"""
DB="""let D={},ver=-1;const L=[];
function val(p){if(p==='.info/connected')return true;if(p==='.info/serverTimeOffset')return 0;let c=D;for(const k of p.split('/')){if(c==null||typeof c!=='object')return null;c=c[k]}return c===undefined?null:c}
const fire=()=>{for(const l of L.slice()){const v=val(l.p),s=JSON.stringify(v);if(s!==l.s){l.s=s;l.f({val:()=>v})}}};
const res=v=>v&&v.__ts?Date.now():v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.entries(v).map(([k,x])=>[k,res(x)])):v;
const call=async(p,v)=>{const j=await(await fetch('/db',{method:'POST',body:JSON.stringify({p,v:res(v)})})).json();if(j.ver>ver){ver=j.ver;D=j.d;fire()}};
setInterval(async()=>{const j=await(await fetch('/db',{method:'POST',body:'{}'})).json();if(j.ver>ver){ver=j.ver;D=j.d;fire()}},60);
export const getDatabase=()=>({}),ref=(d,p)=>({p}),query=r=>r,limitToLast=()=>0,serverTimestamp=()=>({__ts:1});
export const set=(r,v)=>call(r.p,v),update=async(r,v)=>{for(const k in v)await call(r.p+'/'+k,v[k])},remove=r=>call(r.p,null),get=async r=>{await call();const v=val(r.p);return {val:()=>v}};
export const onDisconnect=()=>({remove:async()=>{},set:async()=>{},cancel:async()=>{}}),runTransaction=async()=>({committed:false});
export function onValue(r,f){const l={p:r.p,f,s:undefined};L.push(l);setTimeout(()=>{if(L.includes(l)){const v=val(l.p);l.s=JSON.stringify(v);f({val:()=>v})}},0);return ()=>{const i=L.indexOf(l);if(i>=0)L.splice(i,1)}}"""
ok=lambda n,c,d='':print('PASS' if c else 'FAIL','|',n,'|',d)
def route(rt):
    u=rt.request.url
    for k,v in (('firebase-app',APP),('firebase-auth',AUTH),('firebase-firestore',FS),('firebase-database',DB)):
        if k in u:return rt.fulfill(content_type='text/javascript',body=v,headers={'Access-Control-Allow-Origin':'*'})
    return rt.continue_() if '127.0.0.1' in u else rt.abort()
with sync_playwright() as pw:
    b=pw.chromium.launch();c=b.new_context(viewport={'width':1280,'height':720},locale='zh-TW');c.add_init_script(FAKE);c.route('**/*',route)
    def pg(q,w=390,h=700):
        p=c.new_page();p.set_viewport_size({'width':w,'height':h});p.errs=[];p.on('pageerror',lambda e:p.errs.append(str(e)));p.goto(URL+q);p.wait_for_timeout(500);return p
    say=lambda p,s:p.evaluate("s=>window.__vb.feed(s,true)",str(s))
    FIT="q=>{const r=document.querySelector(q),W=innerWidth+1,H=innerHeight+1;return [r.scrollHeight<=r.clientHeight+1&&r.scrollWidth<=r.clientWidth+1,[...r.querySelectorAll('*')].filter(e=>!e.closest('svg')&&!e.closest('.lhpop,.shard')&&!e.closest('u')&&e.getClientRects().length).filter(e=>{const b=e.getBoundingClientRect();return b.right>W||b.bottom>H||b.left<-1||b.top<-1}).map(e=>e.id||e.className||e.tagName).slice(0,5)]}"
    h=pg('',1280,720);h.click('#liveChip');ok('gate opens',h.is_visible('#lgate'));h.screenshot(path='/tmp/lv_gate.png')
    h.click('#lgHost');h.wait_for_timeout(700);code=h.inner_text('#lhCode');ok('host room',re.fullmatch(r'[1-9]\d{3}',code) is not None,code);ok('qr drawn',h.locator('#lhQr svg').count()==1)
    h.screenshot(path='/tmp/lv_wait.png')
    a=pg('?live='+code);z=pg('?live='+code);o=pg('?view='+code,1920,1080)
    ok('viewer in game',a.is_visible('#game') and code in a.inner_text('#roombar'),a.inner_text('#roombar').replace('\n',' '))
    ok('viewer fits',a.evaluate(FIT,'#game')==[True,[]],str(a.evaluate(FIT,'#game')))
    a.click('#startBtn');z.click('#startBtn');a.wait_for_timeout(600);ok('host sees 2',h.inner_text('#lhOn')=='👥 2',h.inner_text('#lhOn'))
    say(a,1);a.wait_for_timeout(300);ok('no count before start',h.evaluate("()=>document.querySelector('#lhN').textContent")=='1' and a.inner_text('#sCount')=='0')
    h.click('#lhGo');a.wait_for_timeout(700);ok('go',a.evaluate("()=>VB.liveGo()") and '等' not in a.inner_text('#roombar'))
    say(a,'1 1');z.wait_for_timeout(300);ok('waits for the others',h.inner_text('#lhN')=='1',h.inner_text('#lhM'));say(z,1);z.wait_for_timeout(700);ok('everyone said it → 2',h.inner_text('#lhN')=='2' and a.inner_text('#bn')=='2' and z.inner_text('#bn')=='2',h.inner_text('#lhN')+a.inner_text('#bn')+z.inner_text('#bn'))
    say(a,2);a.wait_for_timeout(3300);ok('window closes with one voice → 3',h.inner_text('#lhN')=='3' and z.inner_text('#bn')=='3',h.inner_text('#lhN'))
    say(a,2);a.wait_for_timeout(300);ok('old number ignored',h.inner_text('#lhN')=='3')
    a.wait_for_timeout(300);ok('top list',h.locator('#lhTop li').count()==2,h.inner_text('#lhTop').replace('\n',' '));ok('same tag on phone and big screen',a.evaluate("()=>VB.live().tag") in h.inner_text('#lhTop'))
    ok('obs view mirrors',o.inner_text('#lhN')=='3' and not o.is_visible('.lhctl'),o.inner_text('#lhN'));o.screenshot(path='/tmp/lv_obs.png');h.screenshot(path='/tmp/lv_go.png');a.screenshot(path='/tmp/lv_phone.png')
    ok('dau counted',a.evaluate("()=>window.DAU>0"))
    for n in range(3,31):
        say(a,n);say(z,n);a.wait_for_timeout(330)
        for _ in range(20):
            if h.evaluate("n=>document.querySelector('#lhN').textContent!=String(n)",n) and (n==30 or a.inner_text('#bn')==str(n+1) and z.inner_text('#bn')==str(n+1)):break
            a.wait_for_timeout(150)
    a.wait_for_timeout(500);ok('finished 30',h.evaluate("()=>document.querySelector('#lhBrick').classList.contains('t')") and h.evaluate("()=>document.querySelector('#lhFill').style.width")=='100%',h.inner_text('#lhCap'));ok('voices 59',' 59 ' in h.inner_text('#lhCap'),h.inner_text('#lhCap'));h.wait_for_timeout(300);h.screenshot(path='/tmp/lv_done.png');a.screenshot(path='/tmp/lv_phone_done.png');ok('phone result','30' in a.inner_text('#roombar p'),a.inner_text('#roombar p'))
    # 第二局：不用重進，舊的念過紀錄不會算進來
    h.click('#lhGo');a.wait_for_timeout(900);ok('round 2 starts at 1',h.inner_text('#lhN')=='1' and a.inner_text('#bn')=='1' and h.inner_text('#lhM').startswith('🎤 0'),h.inner_text('#lhM'));say(z,1);say(a,1);a.wait_for_timeout(700);ok('round 2 counts',h.inner_text('#lhN')=='2')
    h.click('#lhSkip');a.wait_for_timeout(500);ok('skip',h.inner_text('#lhN')=='3' and a.inner_text('#bn')=='3')
    h.click('#lhMic');h.wait_for_timeout(900);ok('host mic joins',h.inner_text('#lhOn')=='👥 3' and h.is_visible('#lhost'),h.inner_text('#lhOn'));say(h,3);h.wait_for_timeout(300);ok('host voice counts',h.inner_text('#lhM').startswith('🎤 1'),h.inner_text('#lhM'));h.click('#lhMic');h.wait_for_timeout(700);ok('host mic leaves',h.inner_text('#lhOn')=='👥 2',h.inner_text('#lhOn'))
    # 觀眾離開、再加入
    z.click('#stopBtn');z.wait_for_timeout(700);ok('viewer leaves',z.is_visible('#end') and h.inner_text('#lhOn')=='👥 1',h.inner_text('#lhOn'));z.click('#again');z.wait_for_timeout(700);ok('again rejoins',h.inner_text('#lhOn')=='👥 2' and z.is_visible('#game'))
    # 沒有語音辨識（App 內建瀏覽器）→ 數字鍵盤也能一起玩
    k=c.new_page();k.add_init_script("delete window.webkitSpeechRecognition;delete window.SpeechRecognition;window.SpeechRecognition=undefined;window.webkitSpeechRecognition=undefined");k.set_viewport_size({'width':360,'height':640});k.goto(URL+'?live='+code);k.wait_for_timeout(600);k.click('#startBtn');k.wait_for_timeout(300);n=k.inner_text('#bn');[k.click(f'#pad button[data-d="{d}"]') for d in n];k.click('#pad button[data-d="ok"]');k.wait_for_timeout(300);ok('keypad works in live',k.is_visible('#pad') and k.evaluate("()=>VB.live().mine")==1,n);k.wait_for_timeout(900);ok('keypad fits 360x640',k.evaluate(FIT,'#game')[1]==[],str(k.evaluate(FIT,'#game')));k.screenshot(path='/tmp/lv_pad.png')
    bad=pg('?live='+('9999' if code!='9999' else '9998'));ok('wrong code','找不到' in bad.inner_text('#lgMsg'),bad.inner_text('#lgMsg'))
    h.reload();h.wait_for_timeout(500);h.click('#liveChip');h.click('#lgHost');h.wait_for_timeout(700);ok('host refresh keeps code',h.inner_text('#lhCode')==code)
    for lang in ('zh','en'):
        h.evaluate("l=>document.querySelector(`#langSeg button[data-l=${l}]`).click()",lang)
        for w,hh in [(390,700),(360,640),(844,390),(740,360),(768,1024),(1280,720),(1366,768),(1920,994),(720,1280)]:
            h.set_viewport_size({'width':w,'height':hh});h.wait_for_timeout(120);r=h.evaluate(FIT,'#lhost');ok(f'host fit {w}x{hh} {lang}',r==[True,[]],str(r))
            if lang=='zh' and w in(390,844,720):h.screenshot(path=f'/tmp/lv_h{w}.png')
    h.set_viewport_size({'width':1280,'height':720});h.click('#lhX');a.wait_for_timeout(600);ok('close → viewers told',a.is_visible('#lgate') and '結束' in a.inner_text('#lgMsg'),a.inner_text('#lgMsg'))
    for w,hh in [(360,640),(740,360),(1280,720)]:a.set_viewport_size({'width':w,'height':hh});r=a.evaluate(FIT,'#lgate');ok(f'gate fit {w}x{hh}',r==[True,[]],str(r))
    ok('no page errors',not(h.errs+a.errs+z.errs+o.errs),str(h.errs+a.errs+z.errs+o.errs)[:300]);b.close()
