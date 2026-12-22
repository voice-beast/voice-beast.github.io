import random
ZH='零一二三四五六七八九十百千萬兩上下左右東南西北紅藍綠黃'
ENW='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million up down left right north south east west red blue green yellow'.split()
VOC=['_']+list(ZH)+ENW;ID={w:i for i,w in enumerate(VOC)}
D='零一二三四五六七八九'
def zn(n,r=random):
    if n==0:return '零'
    if n>=10000:
        a,b=divmod(n,10000);return ('兩' if a==2 else zn(a))+'萬'+(('零' if b<1000 else '')+zn(b) if b else '')
    s='';z=False
    for u,c in((1000,'千'),(100,'百'),(10,'十'),(1,'')):
        d=n//u;n%=u
        if d:
            if z and s:s+='零'
            z=False
            if u==10 and d==1 and not s:s+='十'
            elif d==2 and u>=100:s+='兩'+c
            else:s+=D[d]+c
        elif s:z=True
    return s
def en(n):
    o=ENW
    if n<=20:return [o[n]]
    if n<100:return [o[18+n//10]]+([o[n%10]] if n%10 else [])
    if n<1000:return [o[n//100],'hundred']+(en(n%100) if n%100 else [])
    return en(n//1000)+['thousand']+(en(n%1000) if n%1000 else [])
import os;SINGLE=os.environ.get('SINGLE')
GZ='你好 不對 哈哈 這個 然後 媽媽 等一下 我不要 好棒 再來 開始 停 啊 嗯 喔 對 什麼 天氣很好 老師 謝謝 沒有 可以 怎麼念 看我的 快點 加油 今天 電話 蘋果'.split()
GE='hello|wait|no|yes|okay|mom|look at this|again|start|stop|come on|what is it|thank you|I like it|um|ah|let me try|good job|apple|music|phone|water|happy|please|my turn'.split('|')
def pick(l,r=random):
    p=r.random()*(.42 if SINGLE else 1);zh=l=='zh'
    num=lambda n:(zn(n),list(zn(n))) if zh else (' '.join(en(n)),en(n))
    J='，' if zh else ', '
    if p<.42:  # single short items
        q=r.random()
        if q<(.4 if SINGLE else .62):return num(r.randint(1,12) if r.random()<.7 else r.randint(0,20))
        w=r.choice(list(ZH[15:]) if zh else ENW[-12:]);return w,[w]
    if p<.60:return num(r.randint(13,99))
    if p<.68:return num(r.choice([r.randint(100,999),r.randint(1000,9999),r.randint(100,130)]))
    if p<.92:
        a=r.randint(1,18) if r.random()<.75 else r.randint(18,96);k=r.randint(2,6);st=2 if r.random()<.15 else 1
        it=[num(a+i*st) for i in range(k)];j=J if r.random()<.75 else (' ' if not zh else '');return j.join(x[0] for x in it),[t for x in it for t in x[1]]
    return r.choice(GZ if zh else GE),[]
