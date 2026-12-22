import sys,random,numpy as np,time,pickle,sherpa_onnx as s;from texts import *
name,N,seed=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);r=random.Random(seed)
V=lambda m,**k:s.OfflineTtsVitsModelConfig(model=m,noise_scale=.667,noise_scale_w=.8,**k)
C={'aishell3':('zh',lambda:V('vits-icefall-zh-aishell3/model.onnx',lexicon='vits-icefall-zh-aishell3/lexicon.txt',tokens='vits-icefall-zh-aishell3/tokens.txt'))}
for z in('fanchen-C','theresa','eula'):
    d=f'vits-zh-hf-{z}';import glob;C[z]=('zh',lambda d=d:V(glob.glob(d+'/*.onnx')[0],lexicon=d+'/lexicon.txt',tokens=d+'/tokens.txt'))
for z,d in(('libri','vits-piper-en_US-libritts_r-medium'),('vctk','vits-piper-en_GB-vctk-medium')):C[z]=('en',lambda d=d:V(glob.glob(d+'/*.onnx')[0],tokens=d+'/tokens.txt',data_dir=d+'/espeak-ng-data'))
l,f=C[name];t=s.OfflineTts(s.OfflineTtsConfig(model=s.OfflineTtsModelConfig(vits=f(),num_threads=1)));ns=t.num_speakers
S2=str.maketrans('萬兩東紅藍綠黃對這個後媽樣們開嗎謝電話蘋看點沒麼師氣棒','万两东红蓝绿黄对这个后妈样们开吗谢电话苹看点没么师气棒')
out=[];T=time.time();bad=0
for i in range(N):
    tx,lab=pick(l,r);sid=r.randrange(ns);sp=r.choice([.75,.9,1,1.1,1.3])
    try:a=t.generate(tx.translate(S2) if l=='zh' else tx,sid=sid,speed=sp)
    except Exception as e:
        if bad<2:print(repr(e)[:300])
        bad+=1;continue
    x=np.array(a.samples,dtype=np.float32)
    if len(x)<800 or np.abs(x).max()<1e-3 or len(x)>a.sample_rate*9:bad+=1;continue
    k=a.sample_rate/16000;x=np.interp(np.arange(0,len(x),k),np.arange(len(x)),np.convolve(x,np.ones(2)/2,'same') if k>1 else x);x=x/np.abs(x).max()
    e=np.where(np.abs(x)>.02)[0];x=x[max(0,e[0]-320):e[-1]+640]
    out.append(((x*32000).astype(np.int16),[ID[w] for w in lab],l,name,sid,tx))
    if i==30:print(name,ns,'sec/clip',(time.time()-T)/31,flush=True)
pickle.dump(out,open(f'data_{name}_{seed}.pkl','wb'));print(name,len(out),'bad',bad,time.time()-T)
