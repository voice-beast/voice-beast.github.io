import sys,glob,pickle,numpy as np,soundfile as sf;from multiprocessing import Pool;from feat import *;from texts import ID,ENW
from scipy.signal import fftconvolve,resample_poly,butter,sosfilt
BAB=None
def rs(x,f):return np.interp(np.arange(0,len(x),f),np.arange(len(x)),x).astype(np.float32)
def noise(r,n):
    k=r.integers(4)
    if k==0:y=r.normal(size=n)
    elif k==1:y=np.cumsum(r.normal(size=n));y-=sosfilt(butter(1,40,'low',fs=SR,output='sos'),y)
    elif k==2 and BAB is not None:
        y=np.zeros(n)
        for _ in range(5):
            i=r.integers(0,len(BAB)-n);y+=BAB[i:i+n]
    else:y=sosfilt(butter(2,[r.uniform(80,400),r.uniform(900,6000)],'band',fs=SR,output='sos'),r.normal(size=n))
    return y/(np.std(y)+1e-9)
def aug(x,r,kid=True):
    x=x.astype(np.float32)/32768
    if r.random()<.75:x=rs(x,np.exp(r.uniform(np.log(.85),np.log(1.4))))
    if r.random()<.5:
        t=r.uniform(.08,.5);h=r.normal(size=int(t*SR))*np.exp(-6.9*np.arange(int(t*SR))/(t*SR));h[0]=0;h*=r.uniform(.05,.6)/np.sqrt((h**2).sum());h[0]=1;x=fftconvolve(x,h)[:len(x)+1600]
    if r.random()<.5:
        a=r.uniform(-.7,.7);x=x+a*np.concatenate([[0],x[:-1]])
    if r.random()<.15:x=sosfilt(butter(4,r.uniform(3200,4500),'low',fs=SR,output='sos'),x)
    a=int(r.uniform(.05,.9)*SR);b=int(r.uniform(.35,.9)*SR);y=np.concatenate([np.zeros(a),x,np.zeros(b)]);rm=np.sqrt((x**2).mean())+1e-6
    sn=r.uniform(6,45) if r.random()<.6 else r.uniform(45,90);y=y+noise(r,len(y))*rm*10**(-sn/20);g=r.uniform(-38,-3);y=y/np.abs(y).max()*10**(g/20)
    if r.random()<.08:y=np.clip(y*4,-.9,.9)
    return feats(y.astype(np.float32)).astype(np.float16)
def one(a):
    i,(x,l,lang,src,sid,tx),K=a;r=np.random.default_rng(i+int(sys.argv[2]) if len(sys.argv)>2 else i);return [(aug(x,r),l,lang,src,sid) for _ in range(K)]
def real():
    o=[]
    for sp in range(1,61):
        for d in range(10):
            for k in ((0,7,21,33,44) if sp<=52 else (3,)):
                x,r=sf.read(f'amnist/data/{sp:02d}/{d}_{sp:02d}_{k}.wav');x=resample_poly(x,1,3) if r==48000 else x
                e=np.where(np.abs(x)>.04*np.abs(x).max())[0];x=x[max(0,e[0]-300):e[-1]+600];o.append(((x/np.abs(x).max()*32000).astype(np.int16),[ID[ENW[d]]],'en','amnist',sp,str(d)))
    return o
if __name__=='__main__':
    D=[]
    for f in sorted(glob.glob('data_*_[12].pkl')):D+=pickle.load(open(f,'rb'))
    BADG={'啊','嗯','喔','um','ah'};D=[d for d in D if d[5] not in BADG]
    g=np.random.default_rng(11);sg={}
    for d in D:
        if len(d[1])==1 and d[5]:sg.setdefault((d[2],d[1][0]),[]).append(d)
    from texts import zn,en;F=[]
    def clip(l,t):q=sg[(l,t)];return q[g.integers(len(q))]
    for _ in range(7000):   # 快速連念：單字接單字，幾乎沒停頓
        l='zh' if g.random()<.62 else 'en';a=int(g.integers(1,21));n=int(g.integers(2,7));xs=[];ls=[]
        if g.random()<.2:seq=[[ID[w]] for w in g.choice(['上','下','左','右','紅','藍','綠','黃'] if l=='zh' else ENW[-12:],n)]
        else:seq=[[ID[c] for c in (zn(k) if l=='zh' else en(k))] for k in range(a,a+n)]
        try:
            for it in seq:
                for t in it:
                    x=clip(l,t)[0];m=len(x);x=x[int(m*g.uniform(0,.08)):int(m*g.uniform(.8,1))];xs.append(x);ls.append(t)
                if g.random()<.5:xs.append(np.zeros(int(g.uniform(0,.2)*SR),np.int16))
        except KeyError:continue
        F.append((np.concatenate(xs),ls,l,'fast',0,''))
    for w in ('二','up'):   # 弱的字多給
        q=[d for d in D if d[1]==[ID[w]]];D+=q*3
    D+=F
    R=real();tr=[d for d in R if d[4]<=52]
    g=np.random.default_rng(5)   # 同一人連著念的英文數字
    by={}
    for d in tr:by.setdefault((d[4],int(d[5])),[]).append(d)
    for _ in range(1500):
        sp=int(g.integers(1,53));a=int(g.integers(0,8));n=int(g.integers(2,min(5,10-a)+1));xs=[];ls=[]
        for k in range(a,a+n):q=by[(sp,k)];d=q[g.integers(len(q))];xs+=[d[0],np.zeros(int(g.uniform(0,.3)*SR),np.int16)];ls+=d[1]
        tr.append((np.concatenate(xs),ls,'en','amnist',sp,''))
    BAB=np.concatenate([d[0] for d in D[::6]][:2500]).astype(np.float32)/32768
    print({s:sum(d[3]==s for d in D+tr) for s in set(d[3] for d in D+tr)},flush=True)
    K=int(sys.argv[1]);J=[(i,d,4 if d[3] in('fanchen-C','theresa','eula') else K) for i,d in enumerate(D+tr)]
    with Pool(2) as p:o=[y for z in p.imap(one,J,chunksize=50) for y in z]
    pickle.dump(o,open('train.pkl','wb'));print(len(o),sum(len(x[0]) for x in o)/100/3600,'h')
