import json, traceback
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
  class FakeSR{
    constructor(){this.continuous=false;this.interimResults=false;this.maxAlternatives=1;this.lang='';this.onresult=null;this.onstart=null;this.onend=null;this.onerror=null}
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

class Ctx:
    def __init__(self, b, w=1280, h=800, label=''):
        self.ctx = b.new_context(viewport={'width': w, 'height': h})  # fresh context = empty localStorage
        self.ctx.add_init_script(FAKE_SR)
        self.page = self.ctx.new_page()
        self.label = label
        self.page.on('pageerror', lambda e: ERRS.append(f'[{label}] pageerror: {e}'))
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

def T5(b):
    # kid zh mode2: feed current exp in zh
    c = Ctx(b, label='T5a'); c.start('zh', 'kid', 2)
    e0 = c.st()['exp']; f = c.forms(e0)[1]
    s = c.feed(f)
    rec('T5a zh kid mode2 feed current exp', s['count'] == 1 and s['exp'] != e0,
        f"exp {e0} spoken {f} -> exp{s['exp']} cnt{s['count']}"); c.close()
    # adult en mode2
    c = Ctx(b, label='T5b'); c.start('en', 'adult', 2)
    e0 = c.st()['exp']; f = c.forms(e0)[1]
    s = c.feed(f)
    rec('T5b en adult mode2 feed current exp', s['count'] == 1 and s['exp'] != e0,
        f"exp {e0} spoken '{f}' -> exp{s['exp']} cnt{s['count']}"); c.close()
    # adult en mode2 wrong twice -> end
    c = Ctx(b, label='T5c'); c.start('en', 'adult', 2); c.jump(5)
    s1 = c.feed('7'); s2 = c.feed('77')
    rec('T5c en adult mode2 wrong twice ends run', s1['miss'] == 1 and not s1['over'] and s2['over'],
        f"after '7': miss={s1['miss']} over={s1['over']}; after '77': over={s2['over']}")
    c.close()
    # kid zh mode2 wrong twice -> hint only
    c = Ctx(b, label='T5d'); c.start('zh', 'kid', 2); c.jump(5)
    s1 = c.feed('七'); s2 = c.feed('七七')
    rec('T5d zh kid mode2 wrong twice keeps running', s2['unclear'] == 2 and not s2['over'] and not s2['padOn'],
        f"after '七': unclear={s1['unclear']}; after '七七': unclear={s2['unclear']} over={s2['over']} padOn={s2['padOn']}")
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
    p.click('#boardBtn')
    on = p.evaluate("()=>document.getElementById('board').classList.contains('on')") and p.is_visible('#board')
    rows = p.inner_text('#bList')
    rec('T10b family board lists that member', on and 'QA成員' in rows and '11' in rows,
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
    p.click('#boardBtn')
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
    p.click('#boardBtn')
    res = p.evaluate("""()=>{const W=innerWidth;const doc=document.documentElement.scrollWidth;
      const over=[...document.querySelectorAll('#board *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.right>W+1}).slice(0,5).map(e=>e.id||e.className||e.tagName);
      return {W,doc,over}}""")
    rec('T11d board 390 no horizontal overflow', res['doc'] <= res['W'] and not res['over'],
        f"docW={res['doc']} vw={res['W']} overflowing={res['over']}")
    c.close()

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        for fn in [T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11]:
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
