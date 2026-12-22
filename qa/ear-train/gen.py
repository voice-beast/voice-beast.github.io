import sherpa_onnx as s,numpy as np,soundfile as sf,json,subprocess
D='kokoro-multi-lang-v1_0/'
def mk(lang):return s.OfflineTts(s.OfflineTtsConfig(model=s.OfflineTtsModelConfig(kokoro=s.OfflineTtsKokoroModelConfig(model=D+'model.onnx',voices=D+'voices.bin',tokens=D+'tokens.txt',data_dir=D+'espeak-ng-data',dict_dir=D+'dict',lexicon=D+'lexicon-us-en.txt,'+D+'lexicon-zh.txt'),num_threads=2)))
t=mk('');zh='一二三四五六七八九十';Z=lambda n:zh[n-1] if n<=10 else ('' if n<20 else zh[n//10-1])+'十'+(zh[n%10-1] if n%10 else '')
E='one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split();T={2:'twenty',3:'thirty'};En=lambda n:E[n-1] if n<=20 else T[n//10]+('-'+E[n%10-1] if n%10 else '')
out={}
def put(k,txt,sid,sp,rate=1.0):
    a=t.generate(txt,sid=sid,speed=sp);x=np.array(a.samples,dtype=np.float32);i=np.where(np.abs(x)>.015)[0];x=x[max(0,i[0]-400):i[-1]+800];x=x/np.abs(x).max()*.8
    if rate!=1:x=np.interp(np.arange(0,len(x),rate),np.arange(len(x)),x).astype(np.float32)
    out[k]=x;return a.sample_rate
for n in range(1,21):
    sr=put(f'zf{n}',Z(n)+'。',46,1.0);put(f'zk{n}',Z(n)+'。',47,.85,1.22);put(f'ef{n}',En(n)+'.',3,1.0);put(f'ek{n}',En(n)+'.',2,.85,1.22)
for k,x in {'red':'紅','blue':'藍','green':'綠','yellow':'黃','up':'上','down':'下','left':'左','right':'右'}.items():
    put('zf'+k,x+'。',46,1.0);put('ef'+k,k+'.',3,1.0)
pos=0;idx={};buf=[]
for k,x in out.items():idx[k]=[round(pos/sr,3),round(len(x)/sr,3)];buf+=[x,np.zeros(int(.1*sr),np.float32)];pos+=len(x)+int(.1*sr)
sf.write('all.wav',np.concatenate(buf),sr);json.dump(idx,open('idx.json','w'));print(sr,pos/sr,idx['zf1'],idx['zk7'],idx['ef17'])
