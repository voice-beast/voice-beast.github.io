import json, re, traceback
from playwright.sync_api import Browser as _B
_nc=_B.new_context
def _more(self,**k):
    c=_nc(self,**k);c.add_init_script('window.VB_MORE=1');return c  # v35 首頁兩層：檢查時兩層攤開，收起來的模式也打開
_B.new_context=_more
from playwright.sync_api import sync_playwright

import os, sys
# 用法：python3 qa/qa_voicebeast.py [index.html 路徑]，預設是這個檔案上一層的 index.html
HERE = os.path.dirname(os.path.abspath(__file__))
URL = 'file://' + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'index.html'))
os.makedirs('/tmp/qa', exist_ok=True)
OUT = '/tmp/qa/results.json'

# Fake SpeechRecognition so startRec() takes the real (non-keypad) path in headless Chromium.
FAKE_SR = """
(()=>{
  window.__recs=[];
  class FakeSR{
    constructor(){this.continuous=false;this.interimResults=false;this.maxAlternatives=1;this.lang='';this.onresult=null;this.onstart=null;this.onend=null;this.onerror=null;window.__recs.push(this)}
    start(){const s=this;setTimeout(()=>{if(s.onstart)s.onstart()},0)}
    abort(){} stop(){}
  }
  window.SpeechRecognition=FakeSR; window.webkitSpeechRecognition=FakeSR;
})();
"""

RESULTS = []
ERRS = []

def rec(name, ok, detail):
    RESULTS.append({'test': name, 'result': 'PASS' if ok else 'FAIL', 'detail': detail})
    print(('PASS' if ok else 'FAIL'), '|', name, '|', detail, flush=True)

def zh(n):
    U = ['', '一', '二', '三', '四', '五', '六', '七', '八', '九']
    if n <= 9: return U[n]
    if n == 10: return '十'
    if n < 20: return '十' + U[n - 10]
    t, o = divmod(n, 10)
    return U[t] + '十' + (U[o] if o else '')

EN = ['zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve',
      'thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen','twenty']

ITEMS = ['0','1','2','3','4','5','6','7','8','9','up','down','left','right','north','south','east','west']
# 擊碎的文字標籤（與 index.html 的 ILAB 相同），用來檢查 #eHeard 有沒有寫出目標
ILAB = {'zh': {'up':'上 ↑','down':'下 ↓','left':'左 ←','right':'右 →','north':'北 N','south':'南 S','east':'東 E','west':'西 W'},
        'en': {'up':'UP ↑','down':'DOWN ↓','left':'LEFT ←','right':'RIGHT →','north':'NORTH','south':'SOUTH','east':'EAST','west':'WEST'}}

class Ctx:
    def __init__(self, b, w=1280, h=800, label='', sr=True):
        self.ctx = b.new_context(viewport={'width': w, 'height': h})  # fresh context = empty localStorage
        if sr: self.ctx.add_init_script(FAKE_SR)
        else: self.ctx.add_init_script("delete window.SpeechRecognition;delete window.webkitSpeechRecognition;")  # 模擬沒有語音辨識的瀏覽器
        self.page = self.ctx.new_page()
        self.label = label
        self.perrs = []  # 這個情境自己的 pageerror
        self.page.on('pageerror', lambda e: (ERRS.append(f'[{label}] pageerror: {e}'), self.perrs.append(str(e))))
        self.page.on('console', lambda m: ERRS.append(f'[{label}] console.{m.type}: {m.text}') if m.type in ('error', 'warning') else None)
        self.page.goto(URL, wait_until='domcontentloaded')
    def start(self, lang, who, mode):
        p = self.page
        p.click(f'#langSeg button[data-l="{lang}"]')
        p.click(f'#who button[data-w="{who}"]')
        p.click(f'.mode[data-m="{mode}"]')
        p.click('#startBtn')
    def st(self):
        return self.page.evaluate("()=>{const g=window.__vb.state();return {exp:g.exp,count:g.count,miss:g.miss,unclear:g.unclear,padOn:g.padOn,running:g.running,over:g.over,pos:g.pos,text:g.text}}")
    def feed(self, s, final=True):
        return self.page.evaluate("([s,f])=>{window.__vb.feed(s,f);const g=window.__vb.state();return {exp:g.exp,count:g.count,miss:g.miss,unclear:g.unclear,padOn:g.padOn,over:g.over,pos:g.pos}}", [s, final])
    def jump(self, n):
        self.page.evaluate("(n)=>{window.__vb.state().exp=n}", n)
    def forms(self, n):
        return self.page.evaluate("(n)=>window.__vb.forms(n)", n)
    def close(self):
        self.ctx.close()

def steps_run(c, steps):
    ok = True; out = []
    for text, e_exp, e_cnt in steps:
        s = c.feed(text)
        good = s['exp'] == e_exp and s['count'] == e_cnt
        ok = ok and good
        out.append(f"{text}->exp{s['exp']}/cnt{s['count']}" + ('' if good else f" [want exp{e_exp}/cnt{e_cnt}]"))
    return ok, '; '.join(out)

def T1(b):
    # 1a zh accumulating 1..30
    c = Ctx(b, label='T1a'); c.start('zh', 'kid', 1)
    s0 = c.st(); fails = []; acc = ''; s = s0
    for n in range(1, 31):
        acc += zh(n); s = c.feed(acc)
        if s['exp'] != n + 1 or s['count'] != n: fails.append(f"n={n} exp={s['exp']} cnt={s['count']} acc_tail={acc[-6:]}")
    rec('T1a zh kid mode1 1->30 accumulating', s0['exp'] == 1 and s0['running'] and not fails and s['count'] == 30,
        f"start exp={s0['exp']} running={s0['running']}; fails={fails[:3]}; end exp={s['exp']} cnt={s['count']} unclear={s['unclear']}")
    c.close()
    # 1b digits accumulating 1..30
    c = Ctx(b, label='T1b'); c.start('zh', 'kid', 1)
    acc = ''; fails = []; s = None
    for n in range(1, 31):
        acc += str(n); s = c.feed(acc)
        if s['exp'] != n + 1 or s['count'] != n: fails.append(f"n={n} exp={s['exp']} cnt={s['count']}")
    rec('T1b zh kid mode1 digits 1->30 accumulating', not fails, f"fails={fails[:3]}; end exp={s['exp']} cnt={s['count']}")
    c.close()
    # 1c mixed rewrites
    c = Ctx(b, label='T1c'); c.start('zh', 'kid', 1)
    ok, d = steps_run(c, [('一', 2, 1), ('一二', 3, 2), ('一二三', 4, 3), ('1234', 5, 4), ('12345', 6, 5)])
    rec('T1c zh kid rewrite 一二三->1234->12345', ok, d)
    c.close()
    # 1d merged 九 十 -> 90
    c = Ctx(b, label='T1d'); c.start('zh', 'kid', 1)
    ok, d = steps_run(c, [('一二三四五六七八', 9, 8), ('一二三四五六七八90', 11, 10)])
    rec('T1d zh kid merged 九十 -> 90 (expect 2 counted)', ok, d)
    c.close()
    # 1e 逐位念法：22 念成「二二」也算對（v7 起 mode 1 接受中文逐位數字）
    c = Ctx(b, label='T1e'); c.start('zh', 'kid', 1); c.jump(22)
    ok, d = steps_run(c, [('二二', 23, 1)])
    rec('T1e zh kid mode1 exp22 spoken digit-by-digit 二二 -> 23', ok, d)
    c.close()

    # 1f v9：17、18 常被聽成「時期」「是吧」，十八常被寫成「10 8」
    c = Ctx(b, label='T1f'); c.start('zh', 'kid', 1); c.jump(16)
    ok, d = steps_run(c, [('十六', 17, 1), ('十六時期', 18, 2), ('十六時期是吧', 19, 3)])
    c.close()
    c = Ctx(b, label='T1f2'); c.start('zh', 'kid', 1); c.jump(18)
    ok2, d2 = steps_run(c, [('10 8', 19, 1)])
    rec('T1f zh kid 17/18 homophones (時期/是吧) and "10 8" -> 18', ok and ok2, d + ' | ' + d2)
    c.close()

def T2(b):
    cases = [
        ('T2a 99->100->101 zh', 99, [('九十九', 100, 1), ('九十九一百', 101, 2)]),
        ('T2b 99->100->101 digits', 99, [('99', 100, 1), ('99100', 101, 2)]),
        ('T2c 109->110->111 zh', 109, [('一百零九', 110, 1), ('一百零九一百一十', 111, 2)]),
        ('T2d 109->110->111 digits', 109, [('109', 110, 1), ('109110', 111, 2)]),
        ('T2e 999->1000->1001 zh', 999, [('九百九十九', 1000, 1), ('九百九十九一千', 1001, 2)]),
        ('T2f 999->1000->1001 digits', 999, [('999', 1000, 1), ('9991000', 1001, 2)]),
        ('T2g 1999->2000->2001 digits', 1999, [('1999', 2000, 1), ('19992000', 2001, 2)]),
        ('T2h 1999->2000->2001 zh', 1999, [('一千九百九十九', 2000, 1), ('一千九百九十九二千', 2001, 2)]),
    ]
    for name, start, steps in cases:
        c = Ctx(b, label=name); c.start('zh', 'adult', 1); c.jump(start)
        ok, d = steps_run(c, steps)
        rec(name, ok, d); c.close()

def T3(b):
    cases = [
        (200, '兩百', 201), (200, '二百', 201), (2, '兩', 3),
        (10, '一十', 11), (10, '十', 11), (10, '是', 11), (10, '時', 11),
        (20, '二時', 21), (19, '十久', 20), (19, '十九', 20),
    ]
    for start, text, want in cases:
        c = Ctx(b, label='T3'); c.start('zh', 'kid', 1); c.jump(start)
        ok, d = steps_run(c, [(text, want, 1)])
        rec(f'T3 zh variant exp{start} spoken {text}', ok, d); c.close()

def T4(b):
    # accumulate one..twenty-one
    words = EN[1:] + ['twenty one']
    c = Ctx(b, label='T4a'); c.start('en', 'adult', 1)
    acc = ''; fails = []; s = None
    for n, w in enumerate(words, start=1):
        acc = (acc + ' ' + w).strip(); s = c.feed(acc)
        if s['exp'] != n + 1 or s['count'] != n: fails.append(f"n={n} ({w}) exp={s['exp']} cnt={s['count']}")
    rec('T4a en adult mode1 one..twenty one accumulating', not fails, f"fails={fails[:4]}; end exp={s['exp']} cnt={s['count']} miss={s['miss']}")
    c.close()
    cases = [
        (100, 'one hundred', 101, 1), (100, 'a hundred', 101, 1),
        (101, 'one hundred and one', 102, 1), (101, 'one hundred one', 102, 1),
        (1000, 'one thousand', 1001, 1),
    ]
    for start, text, want, cnt in cases:
        c = Ctx(b, label='T4'); c.start('en', 'adult', 1); c.jump(start)
        ok, d = steps_run(c, [(text, want, cnt)])
        rec(f'T4 en adult exp{start} spoken "{text}"', ok, d); c.close()

def smash_wrongs(c, exp, n=3):
    # 挑「另一個項目」的念法當成念錯：不能跟目前要的念法互相包含（否則會被算成念對）
    ef = c.forms(exp); out = []
    for it in ITEMS:
        if it == exp: continue
        w = c.forms(it)[0]
        if any(x in w or w in x for x in ef): continue
        out.append(w)
        if len(out) == n: break
    return out

def T5(b):
    # v7 擊碎：目標是字串項目（0–9、上下左右、東南西北），念對加時間、念錯不結束、時間到才結束
    # 5a 小孩中文：連續念對 5 個
    c = Ctx(b, label='T5a'); c.start('zh', 'kid', 2)
    seen = []; s = None
    for _ in range(5):
        e = c.st()['exp']; seen.append(e)
        s = c.feed(c.forms(e)[0])
    st = c.st()
    rec('T5a zh kid smash: 5 correct items counted, still running',
        s['count'] == 5 and st['running'] and not st['over'] and all(x in ITEMS for x in seen),
        f"items={seen}; count={st['count']} running={st['running']} over={st['over']} exp now={st['exp']}")
    c.close()
    # 5b 大人英文：連續念對 5 個（同一流程）
    c = Ctx(b, label='T5b'); c.start('en', 'adult', 2)
    seen = []; s = None
    for _ in range(5):
        e = c.st()['exp']; seen.append(e)
        s = c.feed(c.forms(e)[0])
    st = c.st()
    rec('T5b en adult smash: 5 correct items counted, still running',
        s['count'] == 5 and st['running'] and not st['over'] and all(x in ITEMS for x in seen),
        f"items={seen}; count={st['count']} running={st['running']} over={st['over']} exp now={st['exp']}")
    # 5c 念錯 3 次：還在跑、分數不變、不開鍵盤（同一局接著測 5d、5e）
    cur = st['exp']; wr = smash_wrongs(c, cur, 3)
    res = [c.feed(w) for w in wr]
    st2 = c.st()
    rec('T5c en adult smash: 3 wrong things keep running, count unchanged, no keypad',
        len(wr) == 3 and st2['running'] and not st2['over'] and st2['count'] == 5 and not st2['padOn'],
        f"wrong feeds={wr}; miss={st2['miss']} running={st2['running']} over={st2['over']} count={st2['count']} padOn={st2['padOn']}")
    # 5d 等時間到（不輸入），結束畫面與秒數、#eHeard 寫出目標
    target = cur
    tlabel = str(target) if target.isdigit() else ILAB['en'][target]
    ended = wait_end(c.page, timeout=12000)
    txt = c.page.inner_text('#endScore').strip()
    heard = c.page.inner_text('#eHeard').strip()
    st3 = c.st()
    secs_ok = ('秒' in txt) or txt.endswith('s')
    rec('T5d smash ends only when time runs out: #end, #endScore in seconds, #eHeard has target',
        ended and st3['over'] and secs_ok and tlabel in heard,
        f"end screen={ended}; endScore='{txt}'; eHeard='{heard[:80]}'; target label='{tlabel}' (exp when time ran out={target})")
    # 5e 家庭排行榜的擊碎分頁要列出一筆
    try:
        c.page.locator('#home2').evaluate('el => el.click()')
        wait_home(c.page)
        c.page.click('#boardBtn:visible, #boardBtn2:visible')
        c.page.click('#bMode button[data-g="smash"]'); c.page.click('#bKind button[data-k="smash"]')
        c.page.wait_for_timeout(300)
        tabs = c.page.evaluate("()=>[...document.querySelectorAll('#bMode button')].map(b=>b.dataset.g)")
        me = c.page.inner_text('#bMe').strip()
        rec('T5e v20 board has three mode tabs and smash tab opens', tabs == ['count','sprint','smash'] and len(me) > 0, f"tabs={tabs} bMe='{me[:60]}'")
    except Exception as e:
        rec('T5e v20 board has three mode tabs and smash tab opens', False, f"error: {e}")
    c.close()
    # 5f 麥克風被拒絕：擊碎不開鍵盤，改顯示「要用麥克風」的提示
    c = Ctx(b, label='T5f'); c.start('en', 'adult', 2)
    c.page.evaluate("()=>{const r=window.__recs[window.__recs.length-1];if(r&&r.onerror)r.onerror({error:'not-allowed'})}")
    c.page.wait_for_timeout(200)
    st = c.st()
    rec('T5f smash mic denied does not open the keypad', (not st['padOn']) and c.page.evaluate("()=>/mic|麥克風/i.test(document.querySelector('#hint').textContent)"),
        f"after not-allowed: padOn={st['padOn']} running={st['running']} over={st['over']}")
    c.close()
    # 5g 瀏覽器沒有語音辨識：擊碎不該開鍵盤（規格：鍵盤在擊碎中永遠不開）
    c = Ctx(b, label='T5g', sr=False); c.start('zh', 'kid', 2)
    has_sr = c.page.evaluate("()=>!!(window.SpeechRecognition||window.webkitSpeechRecognition)")
    st = c.st()
    rec('T5g smash without speech API does not open the keypad', (not st['padOn']) and c.page.evaluate("()=>/mic|麥克風/i.test(document.querySelector('#hint').textContent)"),
        f"speech API present={has_sr}; padOn={st['padOn']} running={st['running']}")
    c.close()

def T6(b):
    c = Ctx(b, label='T6a'); c.start('zh', 'kid', 1)
    ok1, d1 = steps_run(c, [('一二三四五', 6, 5), ('六', 7, 6)])
    rec('T6a new segment after restart short text 六', ok1, d1); c.close()
    c = Ctx(b, label='T6b'); c.start('zh', 'kid', 1)
    ok1, d1 = steps_run(c, [('一二三四五', 6, 5), ('五六', 7, 6)])
    rec('T6b new segment restart repeats 五六', ok1, d1); c.close()
    c = Ctx(b, label='T6c'); c.start('zh', 'kid', 1)
    s1 = c.feed('五'); s2 = c.feed('五五'); s3 = c.feed('五五五')
    rec('T6c kid 3 wrong numbers opens keypad', s3['padOn'] and s3['unclear'] == 3 and s3['exp'] == 1,
        f"unclear {s1['unclear']}->{s2['unclear']}->{s3['unclear']}; padOn={s3['padOn']} exp={s3['exp']} over={s3['over']}")
    c.close()

def fb_open(page):
    # 首頁的回報連結在 .foot 裡，版面高度超過視窗、body 不能捲動，Playwright 的 click 會判定「在視窗外」；
    # 這裡直接觸發 click 事件，測的是彈窗本身，不是捲動。可見性另由 T7b 單獨檢查。
    page.locator('#home .fbopen').evaluate('el => el.click()')

def T7(b):
    c = Ctx(b, label='T7')
    fb_open(c.page)
    opened = c.page.evaluate("()=>document.getElementById('fbm').classList.contains('on')")
    c.page.fill('#fbMsg', 'QA test message')
    c.page.click('#fbSend')
    try:
        c.page.wait_for_function("()=>document.getElementById('fbSt').textContent.length>0", timeout=60000)
    except Exception as e:
        pass
    st = c.page.evaluate("()=>[document.getElementById('fbSt').textContent, document.getElementById('fbSend').disabled]")
    rec('T7 feedback modal opens, sends, shows status without JS error', opened and bool(st[0]) and not st[1],
        f"modal opened={opened}; status='{st[0]}'; send button disabled={st[1]}")
    c.close()

def T8(b):
    for w, h in [(390, 844), (1280, 800)]:
        c = Ctx(b, w, h, label=f'T8-{w}')
        def sw():
            return c.page.evaluate("()=>[document.documentElement.scrollWidth, document.body.scrollWidth, innerWidth]")
        res = {}
        res['home'] = sw()
        fb_open(c.page); res['fbmodal'] = sw()
        c.page.click('#fbClose')
        c.start('zh', 'kid', 1); res['game'] = sw()
        c.page.click('#quit'); c.page.wait_for_timeout(500); res['end'] = sw()
        c.page.click('#home2'); c.page.click('.mode[data-m="3"]'); c.page.wait_for_timeout(100); res['soon'] = sw()
        bad = {k: v for k, v in res.items() if v[0] > v[2] or v[1] > v[2]}
        rec(f'T8 layout {w}x{h} no horizontal overflow', not bad,
            '; '.join(f"{k}: docW={v[0]} bodyW={v[1]} vw={v[2]}" for k, v in res.items()))
        c.close()

def wait_end(page, timeout=5000):
    try:
        page.wait_for_function("()=>document.getElementById('end').classList.contains('on')", timeout=timeout)
        return True
    except Exception:
        return False

def wait_home(page, timeout=5000):
    try:
        page.wait_for_function("()=>document.getElementById('home').classList.contains('on')", timeout=timeout)
        return True
    except Exception:
        return False

def T9(b):
    # v6 mode 1 rules: never fails
    # 9a 大人連續 3 個念錯的數字：還在跑，之後念對照樣計數
    c = Ctx(b, label='T9a'); c.start('zh', 'adult', 1)
    s1 = c.feed('七'); s2 = c.feed('七七'); s3 = c.feed('七七七')
    running = c.st()['running']
    s4 = c.feed('七七七一')
    rec('T9a mode1 adult 3 wrong numbers still running',
        s3['miss'] == 3 and running and not s3['over'] and s3['count'] == 0 and s4['count'] == 1 and s4['exp'] == 2,
        f"miss {s1['miss']}->{s2['miss']}->{s3['miss']}; running={running} over={s3['over']}; then 一 -> exp{s4['exp']} cnt{s4['count']}")
    c.close()
    # 9b 停止鍵：跑的時候看得到，按下去結束並顯示結果
    c = Ctx(b, label='T9b'); c.start('zh', 'adult', 1)
    vis = c.page.is_visible('#stopBtn')
    c.feed('一'); c.feed('一二')
    c.page.click('#stopBtn')
    ended = wait_end(c.page)
    st = c.st()
    m1 = c.page.inner_text('#m1res').strip()
    rec('T9b stop button visible during mode1 run and ends it',
        vis and ended and st['over'] and not st['running'] and st['count'] == 2 and bool(m1),
        f"visible={vis}; end screen={ended}; over={st['over']} running={st['running']} count={st['count']}; m1res chars={len(m1)}")
    c.close()
    # 9c ts 長度 == 數到的數字個數，且時間不倒退
    c = Ctx(b, label='T9c'); c.start('zh', 'kid', 1)
    acc = ''
    for n in range(1, 13):
        acc += str(n); c.feed(acc)
    g = c.page.evaluate("()=>{const g=window.__vb.state();return {len:g.ts.length,count:g.count,mono:g.ts.every((x,i)=>i===0||x>=g.ts[i-1])}}")
    rec('T9c mode1 ts length equals count', g['len'] == g['count'] == 12 and g['mono'],
        f"ts.length={g['len']} count={g['count']} nondecreasing={g['mono']}")
    c.close()

def T10(b):
    # 10 家庭成員：新增一位，連玩 11 局（數到 1..11），檢查 vb_runs_ 只留 10 局
    c = Ctx(b, label='T10'); p = c.page
    p.click('#who button[data-w="kid"]')
    p.fill('#pNew', 'QA成員'); p.click('#pAdd')
    pid = json.loads(p.evaluate("()=>localStorage.getItem('vb_cur')") or '"p1"')
    all_start_1 = True; counts_ok = True; got = []; home2_first_hidden = None; home2_bottoms = []
    for n in range(1, 12):
        c.start('zh', 'kid', 1)
        if c.st()['exp'] != 1: all_start_1 = False
        acc = ''
        for k in range(1, n + 1):
            acc += str(k); c.feed(acc)
        got.append(c.st()['count'])
        if got[-1] != n: counts_ok = False
        p.click('#stopBtn')
        if not wait_end(p): counts_ok = False; break
        p.wait_for_timeout(300)
        # 結束畫面的「回首頁」：現況每局結果列表變長後會被推到視窗外（body 不能捲動）。
        # 這裡用 JS click 繼續測，另外單獨記錄是否可以直接點到。
        bottom = p.evaluate("()=>{const e=document.getElementById('home2');e.scrollIntoView({block:'end'});const r=e.getBoundingClientRect();return Math.round(r.bottom<=innerHeight+1?0:r.bottom)}")
        vh = p.evaluate("()=>innerHeight")
        home2_bottoms.append(bottom)
        if bottom > vh and home2_first_hidden is None: home2_first_hidden = n
        p.locator('#home2').evaluate('el => el.click()')
        if not wait_home(p): counts_ok = False; break
    raw = p.evaluate("(id)=>localStorage.getItem('vb_runs_'+id)", pid)
    runs = json.loads(raw) if raw else []
    reaches = sorted(r['reach'] for r in runs)
    files = p.evaluate("(id)=>Object.keys(localStorage).filter(k=>k.startsWith('vb_rund_'+id+'_')).length", pid)
    kept = set(reaches)
    dropped = sorted(set(range(1, 12)) - kept)
    rec('T10a family member 11 short runs keep exactly 10 (best 5 + worst 5)',
        counts_ok and all_start_1 and len(runs) == 10 and 11 in kept and 1 in kept and kept == set(range(1, 12)) - {6} and files == 10,
        f"runs={len(runs)} reaches={reaches} dropped={dropped} ts files={files} counts={got} all_start_at_1={all_start_1}")
    rec('T10c end screen home button reachable by scrolling (all 11 runs)', home2_first_hidden is None,
        f"first run whose 回首頁 button sits below the viewport: run {home2_first_hidden}; bottoms={home2_bottoms}" if home2_first_hidden else f"bottoms={home2_bottoms}")
    p.click('#boardBtn:visible, #boardBtn2:visible')
    on = p.evaluate("()=>document.getElementById('board').classList.contains('on')") and p.is_visible('#board')
    rows = p.inner_text('#bList')
    rec('T10b v11 world board never shows family member names', on and 'QA成員' not in rows,
        f"board on={on}; bList='{rows[:80]}'")
    c.close()

def T11(b):
    # 11a 大人首頁：沒登入時顯示 Google 登入鈕
    c = Ctx(b, label='T11a'); p = c.page
    p.click('#who button[data-w="adult"]')
    try:
        p.wait_for_selector('#gIn', state='visible', timeout=3000); shown = True
    except Exception:
        shown = False
    rec('T11a adults home shows #gIn when not signed in', shown, f"#gIn visible={shown}")
    c.close()
    # 11b 排行榜按鈕開啟 #board
    c = Ctx(b, label='T11b'); p = c.page
    p.click('#boardBtn:visible, #boardBtn2:visible')
    on = p.evaluate("()=>document.getElementById('board').classList.contains('on')") and p.is_visible('#board')
    rec('T11b #boardBtn opens #board', on, f"board visible={on}")
    c.close()
    # 11c 首頁的回報連結要不捲動就看得到（現況：版面超出視窗，會失敗）
    for w, h in [(1280, 800), (390, 844)]:
        c = Ctx(b, w, h, label=f'T11c-{w}')
        r = c.page.evaluate("()=>{const e=document.querySelector('#home .fbopen');e.scrollIntoView({block:'end'});const r=e.getBoundingClientRect();return {bottom:r.bottom,vh:innerHeight+1}}")
        rec(f'T11c {w}x{h} home feedback link reachable by scrolling', r['bottom'] <= r['vh'],
            f"link bottom={round(r['bottom'])}px, viewport height={r['vh']}px; body overflow hidden so the page cannot scroll to it")
        c.close()
    # 11d 排行榜在 390 寬不橫向溢出
    c = Ctx(b, 390, 844, label='T11d'); p = c.page
    p.click('#boardBtn:visible, #boardBtn2:visible')
    res = p.evaluate("""()=>{const W=innerWidth;const doc=document.documentElement.scrollWidth;
      const over=[...document.querySelectorAll('#board *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.right>W+1}).slice(0,5).map(e=>e.id||e.className||e.tagName);
      return {W,doc,over}}""")
    rec('T11d board 390 no horizontal overflow', res['doc'] <= res['W'] and not res['over'],
        f"docW={res['doc']} vw={res['W']} overflowing={res['over']}")
    c.close()

def T13(b):
    # v10 不登入上全世界排行榜：裝置最佳成績合併家人，名字只用匿名代碼，不帶家人名字
    c = Ctx(b, label='T13'); p = c.page
    p.evaluate("""()=>{localStorage.setItem('vb_profiles',JSON.stringify([{id:'p1',name:'我'},{id:'pX',name:'小明'}]));
      localStorage.setItem('vb_runs_p1',JSON.stringify([{at:1,reach:50,dur:40,t100:null,t1000:null}]));
      localStorage.setItem('vb_runs_pX',JSON.stringify([{at:2,reach:130,dur:90,t100:61.2,t1000:null}]));
      localStorage.setItem('vb_runs_g_abc',JSON.stringify([{at:3,reach:999,dur:900,t100:30}]));
      localStorage.setItem('vb_smash_pX',JSON.stringify([{at:4,sec:12.5,items:9}]));}""")
    r = p.evaluate("()=>({b:window.VB._deviceBest(),n:window.VB._anonName('abcdefXy12')})")
    b = r['b']; n = r['n']
    ok = b.get('reach') == 130 and b.get('t100') == 61.2 and b.get('smash') == 12.5 and 't1000' not in b and n.endswith('#XY12') and '小明' not in n
    rec('T13 anon world entry: device best merges family (not Google), name is anon code', ok, f"best={b} name={n}")
    c.close()

def T14(b):
    # v12 大廳推薦房間：人最多 > 數最遠 > 1 號房；過期的在線人數不算；結束畫面有去多人房間的按鈕
    c = Ctx(b, 390, 844, label='T14'); p = c.page
    r = p.evaluate("""()=>{const f=window.VB._pickRoom,now=1e12;return [
      f({3:{on:2,n:5,upd:now-1000},7:{on:4,n:2,upd:now-1000},9:{on:9,n:900,upd:now-200000}},now),
      f({3:{on:0,n:5,upd:now},9:{on:9,n:900,upd:now-200000}},now), f({},now)]}""")
    ok = r[0]['r'] == 7 and r[0]['total'] == 6 and r[1]['r'] == 7 and r[1]['total'] == 0 and r[2]['r'] == 7
    rec('T14a lobby picks busiest, else meeting room 7 (v15)', ok, str(r))
    c.start('zh', 'kid', 1); c.feed('1 2 3'); p.click('#stopBtn'); wait_end(p)
    vis = p.is_visible('#goRooms'); p.click('#goRooms')
    on = p.evaluate("()=>document.getElementById('soon').classList.contains('on')")
    rec('T14b end screen button opens the lobby', vis and on, f"visible={vis} lobby={on}")
    c.close()

def T15(b):
    # v13 邀請朋友：房號解析、?room=7 打開會進大廳並把 room 從網址拿掉（nt 保留）、按邀請會複製只含房號的連結、390 寬不溢出
    c = Ctx(b, 390, 844, label='T15'); p = c.page
    r = p.evaluate("()=>['?room=7','?nt=1&room=100','?room=0','?room=101','?room=7abc','?room=-3',''].map(window.VB._linkRoom)")
    rec('T15a room link parsing', r == [7, 100, 0, 0, 0, 0, 0], str(r))
    p.goto(URL + '?nt=1&room=7', wait_until='domcontentloaded')
    on = p.evaluate("()=>document.getElementById('soon').classList.contains('on')"); q = p.evaluate("()=>location.search")
    rec('T15b ?room=7 opens the lobby, room removed from the URL, nt kept', on and q == '?nt=1' and not c.perrs, f"lobby={on} search={q}")
    c.ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
    txt = p.evaluate("""async()=>{const b=document.getElementById('invLobby');window.__cp='';
      Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async x=>{window.__cp=x}}});
      VB._setInvite(b,7);b.hidden=false;b.click();await new Promise(r=>setTimeout(r,100));
      return [window.__cp,b.textContent,document.documentElement.scrollWidth<=innerWidth]}""")
    rec('T15c invite copies a link with only the room number', txt[0].endswith('https://voice-beast.github.io/?room=7') and '✓' in txt[1] and txt[2], str(txt))
    c.close()

def T16(b):
    # v14 結束畫面的邀請按鈕（模式 1 約在 7 號房）、來源判斷、手機不橫向溢出
    c = Ctx(b, 390, 844, label='T16'); p = c.page
    c.start('zh', 'kid', 1); c.feed('1 2 3'); p.click('#stopBtn'); wait_end(p)
    vis = p.is_visible('#invEnd'); txt = p.inner_text('#invEnd'); r = p.evaluate("()=>[document.getElementById('invEnd').dataset.r,document.documentElement.scrollWidth<=innerWidth]")
    rec('T16a end screen invite button points to room 7', vis and '7' in txt and r == ['7', True] and not c.perrs, f"{vis} {txt} {r}")
    q = p.evaluate("()=>[['?src=yt',''],['?room=7&src=yt',''],['','https://www.youtube.com/'],['?room=3','https://youtu.be/x'],['','https://notyoutube.com/'],['?src=ytx',''],['','']].map(x=>window.VB._srcOf(x[0],x[1]).join('+'))")
    rec('T16b visit source', q == ['yt', 'yt+room', 'yt', 'yt+room', '', '', ''], str(q))
    c.close()

def T17(b):
    # v16 世界榜的匿名名字依看的人的語言顯示
    c = Ctx(b, 390, 844, label='T17'); p = c.page
    names = "['小朋友 #AB12','Kid #CD34','玩家 #EF56','Player #GH78','TEST 測試員','Kid #abc']"
    p.click('#langSeg button[data-l="en"]')
    en = p.evaluate(f"()=>{names}.map(window.VB._locName)")
    p.click('#langSeg button[data-l="zh"]')
    zh = p.evaluate(f"()=>{names}.map(window.VB._locName)")
    ok = en == ['Kid #AB12','Kid #CD34','Player #EF56','Player #GH78','TEST 測試員','Kid #abc'] and zh == ['小朋友 #AB12','小朋友 #CD34','玩家 #EF56','玩家 #GH78','TEST 測試員','Kid #abc']
    rec('T17 anonymous names follow the viewer language (v16)', ok, f"{en} {zh}")
    c.close()

def T18(b):
    # v17 擊碎結束畫面有「全世界第幾名」的位置（離線時顯示連不上）
    c = Ctx(b, 390, 844, label='T18'); p = c.page
    c.start('zh', 'kid', 2)
    p.evaluate("()=>good()")  # 先念對一個
    wait_end(p, timeout=12000)
    has = p.evaluate("()=>!!document.querySelector('#m1res .rank')")
    rec('T18 smash end screen has a world-rank slot (v17)', has and not c.perrs, str(has))
    c.close()

def T12(b):
    # v7 模式三：開啟即時大廳 #soon、100 個房間按鈕、390 寬不橫向溢出、沒有 pageerror
    c = Ctx(b, 390, 844, label='T12'); p = c.page
    p.click('.mode[data-m="3"]')
    try:
        p.wait_for_function("()=>document.getElementById('soon').classList.contains('on')", timeout=5000); shown = True
    except Exception:
        shown = False
    n = p.evaluate("()=>document.querySelectorAll('#rgrid button').length")
    try:
        p.wait_for_function("()=>document.querySelector('#rboard li')", timeout=20000)
    except Exception:
        pass
    board = p.inner_text('#rboard').strip()
    res = p.evaluate("()=>[document.documentElement.scrollWidth, document.body.scrollWidth, innerWidth]")
    no_overflow = res[0] <= res[2] and res[1] <= res[2]
    rec('T12 mode3 lobby: #soon shown, 100 room buttons, no overflow at 390, no pageerror',
        shown and n == 100 and no_overflow and not c.perrs,
        f"soon shown={shown}; rgrid buttons={n}; docW={res[0]} bodyW={res[1]} vw={res[2]}; pageerrors={len(c.perrs)}; rboard='{board[:60]}'")
    c.close()

def T19(b):
    # v18 首頁頁尾連到 sitemap 裡每一篇 learn/ 文章（SEO 救援）；手機首頁仍一個畫面不捲動
    import re as _re, os as _os
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    sm = open(_os.path.join(root, 'sitemap.xml'), encoding='utf-8').read()
    arts = sorted(set(_re.findall(r'voice-beast\.github\.io/(learn/[a-z0-9-]+\.html)', sm)))
    c = Ctx(b, 390, 844, label='T19'); p = c.page
    hrefs = p.evaluate("()=>[...document.querySelectorAll('.foot .artlist a')].map(a=>a.getAttribute('href'))")
    missing = [a for a in arts if a not in hrefs]
    fit = p.evaluate("()=>document.documentElement.scrollHeight<=innerHeight+1")
    rec('T19 home footer links every learn article in sitemap (v18), mobile still one screen', not missing and fit and len(arts) > 0,
        f"articles={len(arts)} missing={missing} fit={fit}")
    c.close()

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        for fn in [T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15, T16, T17, T18, T19]:
            try:
                fn(b)
            except Exception as e:
                rec(fn.__name__ + ' crashed', False, traceback.format_exc(limit=2).replace('\n', ' | '))
        b.close()
    print('--- console/page errors ---')
    for e in ERRS: print(e)
    json.dump({'results': RESULTS, 'errors': ERRS}, open(OUT, 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
