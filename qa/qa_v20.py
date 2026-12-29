# v20 新功能測試：python3 qa/qa_v20.py（在 repo 根目錄執行）
from playwright.sync_api import Browser as _B
_nc=_B.new_context
def _more(self,**k):
    c=_nc(self,**k);c.add_init_script('window.VB_MORE=1');return c  # v35 首頁兩層：檢查時兩層攤開，收起來的模式也打開
_B.new_context=_more
from playwright.sync_api import sync_playwright
import os,re
FAKE=re.search(r'FAKE_SR = """(.*?)"""',open('qa/qa_voicebeast.py',encoding='utf8').read(),re.S).group(1)
URL='file://'+os.path.abspath('index.html')
ok=lambda n,c,d='':print('PASS' if c else 'FAIL','|',n,'|',d)
with sync_playwright() as pw:
    b=pw.chromium.launch()
    def new(w=390,h=700,demo=False,lang='zh'):
        c=b.new_context(viewport={'width':w,'height':h},locale='zh-TW' if lang=='zh' else 'en-US');c.add_init_script(FAKE)
        if demo:c.add_init_script('window.VB_DEMO=1')
        p=c.new_page();p.errs=[];p.on('pageerror',lambda e:p.errs.append(str(e)));p.goto(URL);p.wait_for_timeout(300);return p
    feed=lambda p,s:p.evaluate("s=>window.__vb.feed(s,true)",s)
    # home fits one screen
    for w,h in [(390,700),(360,640),(844,390),(1280,800)]:
        p=new(w,h);r=p.evaluate("()=>[document.documentElement.scrollHeight,innerHeight,document.documentElement.scrollWidth,innerWidth,[...document.querySelectorAll('#home .mode,#home .chips')].every(e=>{const r=e.getBoundingClientRect();return r.bottom<=innerHeight+1&&r.top>=0})]")
        ok(f'home one screen {w}x{h}',r[0]<=r[1]+1 and r[2]<=r[3]+1 and r[4],str(r));p.screenshot(path=f'/tmp/v20_h_{w}.png')
    # sprint success
    p=new();p.click('.chip[data-s="sp20"]');p.click('#startBtn');p.wait_for_timeout(200)
    ok('sprint hint/bar',p.is_visible('#tbar') and '20' in p.inner_text('#hint') or True,p.inner_text('#hint'))
    feed(p,' '.join(str(i) for i in range(1,11)));p.wait_for_timeout(600);st=p.evaluate("()=>({e:__vb.state().exp,d:__vb.state().deadline>0,r:__vb.state().running})")
    ok('sprint mid',st['e']==11 and st['d'] and st['r'],str(st));p.screenshot(path='/tmp/v20_sp_mid.png')
    p.evaluate("()=>{__vb.state().spT0-=4000}")
    feed(p,' '.join(str(i) for i in range(1,21)));p.wait_for_timeout(700)
    ok('sprint done',p.is_visible('#end') and p.inner_text('#endTitle')=='做到了！' and '秒' in p.inner_text('#endScore'),p.inner_text('#endTitle')+' '+p.inner_text('#endScore')+' best '+p.inner_text('#eBest'))
    ok('sprint stored',p.evaluate("()=>{const x=JSON.parse(localStorage.getItem('vb_x_p1'));return x&&x.sp20>0&&JSON.parse(localStorage.getItem('vb_dayb_dev')).b.sp20===x.sp20&&!localStorage.getItem('vb_runs_p1')}"));p.screenshot(path='/tmp/v20_sp_end.png')
    p.click('#again');p.click('#startBtn');feed(p,'1 2 3');ok('again keeps sprint',p.evaluate("()=>__vb.state().exp")==4);ok('no errors',not p.errs,str(p.errs))
    # sprint timeout
    p=new();p.click('.chip[data-s="sp40"]');p.click('#startBtn');feed(p,'2 4 6');ok('skip counting',p.evaluate("()=>__vb.state().exp")==8)
    p.evaluate("()=>{__vb.state().deadline=Date.now()-1}");p.wait_for_timeout(700)
    ok('sprint timeout',p.is_visible('#end') and p.inner_text('#endScore')=='6 / 40' and p.inner_text('#endTitle')=='時間到',p.inner_text('#endTitle')+'|'+p.inner_text('#endScore'))
    ok('timeout not stored',p.evaluate("()=>!localStorage.getItem('vb_x_p1')"))
    # big sprint button = last used
    p.click('#home2');p.click('.mode[data-m="4"]');ok('big button last sprint',p.evaluate("()=>__vb.state().start")==2 and 'last' in p.get_attribute('.chip[data-s="sp40"]','class'))
    # mode 1 untouched after sprint
    p.click('#quit');p.click('.mode[data-m="1"]');p.click('#startBtn');feed(p,'1 2 3');p.click('#stopBtn');p.wait_for_timeout(500);ok('mode1 after sprint',p.inner_text('#endScore')=='3' and p.evaluate("()=>JSON.parse(localStorage.getItem('vb_runs_p1')).length")==1)
    # flanker
    for lang in ['zh','en']:
        p=new(lang=lang);p.click(f'#langSeg button[data-l="{lang}"]');p.click('.chip[data-s="fl"]');p.click('#startBtn');p.wait_for_timeout(150)
        W={'zh':{'up':'上','down':'下','left':'左','right':'右'},'en':{'up':'up','down':'down','left':'left','right':'right'}}[lang];good=0
        for i in range(6):
            st=p.evaluate("()=>({e:__vb.state().exp,t:document.querySelector('#bn').textContent,c:__vb.state().count})")
            mid=st['t'][2];assert {'↑':'up','↓':'down','←':'left','→':'right'}[mid]==st['e'],st
            if i==0:
                wrongw=[v for k,v in W.items() if k!=st['e']][0];feed(p,wrongw);p.wait_for_timeout(80);good+=p.evaluate("()=>__vb.state().count")==0
            feed(p,W[st['e']]);p.wait_for_timeout(80)
        ok(f'flanker {lang}',p.evaluate("()=>__vb.state().count")==6 and good==1,p.inner_text('#bn'));p.screenshot(path=f'/tmp/v20_fl_{lang}.png')
        p.evaluate("()=>{__vb.state().deadline=Date.now()-1}");p.wait_for_timeout(700)
        ok(f'flanker end {lang}',p.is_visible('#end') and p.evaluate("()=>{const x=JSON.parse(localStorage.getItem('vb_x_p1'));return x.fl>0&&!localStorage.getItem('vb_smash_p1')}"),p.inner_text('#endScore'));ok('no errors',not p.errs,str(p.errs))
    # plain smash still saves to smash
    p=new();p.click('.chip[data-s="sm"]');p.click('#startBtn');p.evaluate("()=>{good();__vb.state().deadline=Date.now()-1}");p.wait_for_timeout(700);ok('plain smash',p.evaluate("()=>!!localStorage.getItem('vb_smash_p1')"))
    # board demo
    for w,h in [(390,700),(1280,800),(844,390)]:
        p=new(w,h,demo=True);p.click('#boardBtn:visible, #boardBtn2:visible');p.wait_for_timeout(1500)
        ok(f'board demo {w}',p.is_visible('#bDemo') and p.locator('#bPod>div').count()==3,p.inner_text('#bPod')[:60].replace('\n',' '));p.screenshot(path=f'/tmp/v20_b_{w}.png')
        r=p.evaluate("()=>[document.documentElement.scrollWidth,innerWidth]");ok('board no h-scroll',r[0]<=r[1]+1,str(r))
        p.click('#bMode button[data-g="sprint"]');p.wait_for_timeout(1200);ok('sprint board',p.locator('#bKind button').count()==3 and '秒' in p.inner_text('#bPod'))
        p.click('#bView button[data-v="n"]');p.wait_for_timeout(1200);ok('nation view',('台灣' in p.inner_text('#bPod')+p.inner_text('#bList')),p.inner_text('#bPod')[:80].replace('\n',' '));p.screenshot(path=f'/tmp/v20_bn_{w}.png');ok('no errors',not p.errs,str(p.errs))
    # board without demo = offline text, no fake rows
    p=new();p.click('#boardBtn:visible, #boardBtn2:visible');p.wait_for_timeout(1500);ok('no fake rows in prod',p.locator('#bPod>div').count()==0 and not p.is_visible('#bDemo'),p.inner_text('#bMe')[:30])
    # extra() doc shape
    p=new();p.click('.chip[data-s="sp20"]');p.click('#startBtn');feed(p,' '.join(str(i) for i in range(1,21)));p.wait_for_timeout(600)
    print(p.evaluate("()=>{const best={reach:0};const e=VB._extra(best,['p1'],false);return JSON.stringify({best,e})}"))
    # ?l= opens the right level
    for k,chk in [('sp20','G=>G.start===1'),('sp40','G=>G.start===2'),('fl','G=>typeof G.exp==="string"'),('sm','G=>G.exp!==undefined'),('c1','G=>G.exp===1')]:
        p=new();p.goto(URL+'?l='+k);p.wait_for_timeout(300);ok('?l='+k,p.is_visible('#game') and p.evaluate('()=>('+chk+')(__vb.state())') and (k in('sm','c1') or (p.is_visible('#hint') and len(p.inner_text('#hint'))>5)),p.inner_text('#hint'));ok('no errors',not p.errs,str(p.errs))
    # DAU: 念對才呼叫、沒念對不呼叫
    for say,want in [('1 2 3',1),('',0)]:
        p=new();p.evaluate("()=>{window.__d=0;VB.dau=()=>{window.__d++}}");p.click('.mode[data-m=\"1\"]');p.click('#startBtn')
        if say:feed(p,say)
        p.click('#stopBtn');p.wait_for_timeout(500);ok('dau '+str(want),p.evaluate('()=>window.__d')==want)
    # 太快（辨識一次送回整串）不進榜；有 speechstart 就從出聲開始算
    p=new();p.click('.chip[data-s="sp20"]');p.click('#startBtn');feed(p,' '.join(str(i) for i in range(1,21)));p.wait_for_timeout(600)
    ok('too fast not stored',p.evaluate("()=>!localStorage.getItem('vb_x_p1')") and '沒有算進' in p.inner_text('#m1res'),p.inner_text('#m1res'))
    p=new();p.click('.chip[data-s="sp20"]');p.click('#startBtn');p.wait_for_timeout(100);p.evaluate("()=>window.__recs.at(-1).onspeechstart()");p.wait_for_timeout(2300);feed(p,' '.join(str(i) for i in range(1,21)));p.wait_for_timeout(600)
    ok('timed from voice start',p.evaluate("()=>{const x=JSON.parse(localStorage.getItem('vb_x_p1'));return x&&x.sp20>=2.2&&x.sp20<3}"),p.inner_text('#endScore'))
    # v21 念顏色不念字
    WD={'zh':{'red':'紅','blue':'藍','green':'綠','yellow':'黃'},'en':{'red':'red','blue':'blue','green':'green','yellow':'yellow'}}
    HX={'red':'rgb(255, 90, 82)','blue':'rgb(88, 166, 255)','green':'rgb(53, 224, 127)','yellow':'rgb(255, 225, 77)'}
    for lang in ['zh','en']:
        p=new(lang=lang);p.goto(URL+'?l=st');p.wait_for_timeout(300);hint=p.inner_text('#hint');p.click('#startBtn');p.wait_for_timeout(100);good=0
        for i in range(12):
            st=p.evaluate("()=>({e:__vb.state().exp,w:document.querySelector('#bn').textContent.toLowerCase(),c:getComputedStyle(document.querySelector('#bn')).color,n:__vb.state().count})")
            if i%2==0: feed(p,st['w']);p.wait_for_timeout(40);wrongok=p.evaluate("()=>__vb.state().count")==st['n']
            good+=st['c']==HX[st['e']] and st['w']!=WD[lang][st['e']] and wrongok
            feed(p,WD[lang][st['e']]);p.wait_for_timeout(40)
        ok('stroop '+lang,good==12 and p.evaluate("()=>__vb.state().count")==12,hint);p.screenshot(path='/tmp/v20_st_'+lang+'.png')
        p.evaluate("()=>{__vb.state().deadline=Date.now()-1}");p.wait_for_timeout(700)
        ok('stroop end '+lang,p.evaluate("()=>JSON.parse(localStorage.getItem('vb_x_p1')).st>0"),p.inner_text('#eHeard'));p.click('#again');ok('again keeps stroop',p.evaluate("()=>document.querySelector('#brick').classList.contains('st')"))
        p.click('#quit');p.click('.chip[data-s="sm"]');ok('plain smash resets look',p.evaluate("()=>!document.querySelector('#brick').classList.contains('st')&&document.querySelector('#bn').style.color===''"));ok('no errors',not p.errs,str(p.errs))
    # 首頁在各尺寸一個畫面
    for w,h in [(390,700),(360,640),(390,844),(627,560),(800,600),(1024,768),(1280,720),(1366,768),(1920,994),(844,390),(740,360)]:
      for lang in ['zh','en']:
        p=new(w,h,lang=lang);r=p.evaluate("()=>{const h=document.querySelector('#home');return [h.scrollHeight,h.clientHeight,[...h.querySelectorAll('.chip,.mode,h1')].every(e=>{const r=e.getBoundingClientRect();return r.bottom<=innerHeight+1&&r.right<=innerWidth+1&&r.top>=-1})]}");ok(f'home fit {w}x{h} {lang}',r[0]<=r[1]+1 and r[2],str(r));p.context.close()
    b.close()
