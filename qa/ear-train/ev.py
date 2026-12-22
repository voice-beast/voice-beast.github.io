import glob,pickle,numpy as np,soundfile as sf,torch,sys;from feat import *;from texts import *;from net import *
def cost(lp,Y,th,t0=0):
    """最早在哪一格接受 Y；cost=對手最好路徑與 Y 路徑的差"""
    c=lp.max(1,keepdims=True)-lp;L=len(Y);INF=1e9;tok=[INF]*L;blk=[INF]*L
    for t in range(t0,len(lp)):
        ct=c[t];nt=[0]*L;nb=[0]*L
        for i,y in enumerate(Y):
            pre=0 if i==0 else min(blk[i-1],tok[i-1] if Y[i-1]!=y else INF)
            nt[i]=min(tok[i],pre)+ct[y];nb[i]=min(tok[i],blk[i])+ct[0]
        tok,blk=nt,nb
        if tok[-1]<th:return t,tok[-1]
    return None,0
rng=np.random.default_rng(3)
def pad(x,sn=float(__import__('os').environ.get('SN','30')),g=-14,a=.5,b=1.):
    y=np.concatenate([np.zeros(int(a*SR)),x/np.abs(x).max(),np.zeros(int(b*SR))]);y=y+rng.normal(size=len(y))*np.sqrt((x**2).mean())/np.abs(x).max()*10**(-sn/20);return (y*10**(g/20)).astype(np.float32),len(x)/SR+a
rs=lambda x,f:np.interp(np.arange(0,len(x),f),np.arange(len(x)),x)
def sets():
    o={}
    q=[]
    for f in sorted(glob.glob('zhreal/records/digit_*/*.wav')):
        d=int(f.split('digit_')[1].split('/')[0]);x,r=sf.read(f);x=x if x.ndim==1 else x[:,0];q.append((rs(x,r/SR),[ID[ENW[d]]],ENW[:10]))
    o['中國口音念英文']=q
    q=[]
    for f in sorted(glob.glob('fsdd/recordings/*_1?.wav')):
        d=int(f.split('/')[-1][0]);x,r=sf.read(f);q.append((rs(x,r/SR),[ID[ENW[d]]],ENW[:10]))
    o['en真人FSDD']=q
    q=[]
    from scipy.signal import resample_poly
    for sp in range(53,61):
        for d in range(10):x,r=sf.read(f'amnist/data/{sp}/{d}_{sp}_5.wav');q.append((resample_poly(x,1,3),[ID[ENW[d]]],ENW[:10]))
    o['en真人AMNIST']=q
    import json;X,r=sf.read('all.wav');I=json.load(open('idx.json'));Zc=dict(red='紅',blue='藍',green='綠',yellow='黃',up='上',down='下',left='左',right='右');wq=[]
    for k in Zc:
        for v,w,al in(('ef',k,list(Zc)),('zf',Zc[k],list(Zc.values()))):
            a,d=I[v+k];x=X[int(a*r):int((a+d)*r)]
            for f in(1,1.12,1.25):wq.append((rs(x,r/SR*f),[ID[w]],al))
    o['顏色方向']=wq
    S=pickle.load(open('set.pkl','rb'));zq=[];eq=[];kq=[]
    for (l,s,n),x in S.items():
        if l=='zh':zq.append((x,[ID[c] for c in zn(n)],None));kq.append((rs(x,1.25),[ID[c] for c in zn(n)],None))
        else:eq.append((x,[ID[c] for c in en(n)],None))
    o['zh合成kokoro1-30']=zq;o['zh合成 小孩調']=kq;o['en合成kokoro1-30']=eq;return o
if __name__=='__main__':
    ck=torch.load(sys.argv[1]);m=Net(len(VOC));m.load_state_dict(ck);m.eval();TH=[float(a) for a in sys.argv[2:]] or [2,4,6,8]
    for nm,q in sets().items():
        P=[]
        for x,Y,al in q:
            y,e=pad(x);lp=torch.log_softmax(m(torch.tensor(feats(y).T)[None])[0].T,1).detach().numpy();zh=VOC[Y[0]] in ZH;lp[:,[i for i,v in enumerate(VOC) if i and (v in ZH)!=zh]]=-99;P.append((lp,Y,al,e))
        s=f'{nm:16s} n={len(q)} '
        g=0
        for lp,Y,al,e in P:
            k=lp.argmax(1);z=[a for i,a in enumerate(k) if a and (i==0 or k[i-1]!=a)];g+=z==Y
        s+=f'greedy {g/len(P):.3f} |'
        for th in TH:
            h=[cost(lp,Y,th) for lp,Y,al,e in P];lat=[t*.04+.225-e for (t,_),(lp,Y,al,e) in zip(h,P) if t is not None]
            fa=[]
            for lp,Y,al,e in P:
                if al:
                    for w in al:
                        if ID[w]!=Y[0]:fa.append(cost(lp,[ID[w]],th)[0] is not None)
                else:
                    f=zn if VOC[Y[0]] in ZH else en
                    for n in(3,7,16,20):
                        W=[ID[c] for c in f(n)]
                        if not any(Y[i:i+len(W)]==W for i in range(len(Y))):fa.append(cost(lp,W,th)[0] is not None)
            s+=f' θ{th:g}: 中{np.mean([t is not None for t,_ in h]):.3f} 誤{np.mean(fa):.3f} 延{np.median(lat):+.2f}'
        print(s,flush=True)
