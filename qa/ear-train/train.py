import sys,pickle,torch,numpy as np,time,random;from net import *;from texts import VOC
D=pickle.load(open('train.pkl','rb'));EP=int(sys.argv[1]);out=sys.argv[2];torch.set_num_threads(2);m=Net(len(VOC))
if len(sys.argv)>3:m.load_state_dict(torch.load(sys.argv[3]))
D=[d for d in D if d[0].shape[0]//4>2*len(d[1])+2]
BS=48;LR=float(sys.argv[4]) if len(sys.argv)>4 else 3e-3;opt=torch.optim.AdamW(m.parameters(),LR,weight_decay=1e-2);n=len(D)//BS;sch=torch.optim.lr_scheduler.OneCycleLR(opt,LR,total_steps=n*EP,pct_start=.15);ema={k:v.clone() for k,v in m.state_dict().items()};T=time.time();R=np.random.default_rng(0)
for ep in range(EP):
    ix=sorted(range(len(D)),key=lambda i:D[i][0].shape[0]+random.random()*60);bs=[ix[i*BS:i*BS+BS] for i in range(n)];random.shuffle(bs);L=0;m.train()
    for j,b in enumerate(bs):
        X=[D[i][0].astype(np.float32) for i in b];mx=max(len(x) for x in X);Z=np.empty((len(b),mx,40),np.float32)
        for a,x in enumerate(X):
            Z[a,:len(x)]=x
            if len(x)<mx:Z[a,len(x):]=x[-20:][R.integers(0,20,mx-len(x))]
            Z[a]+=R.uniform(-.35,.35)
            for _ in range(2):f=R.integers(0,36);w=R.integers(0,6);Z[a,:,f:f+w]=Z[a].mean()
            t=R.integers(0,mx);Z[a,t:t+R.integers(0,6)]=Z[a].mean()
        o=torch.log_softmax(m(torch.tensor(Z).transpose(1,2)),1).permute(2,0,1);tg=[D[i][1] for i in b]
        l=F.ctc_loss(o,torch.tensor(sum(tg,[]),dtype=torch.long),torch.full((len(b),),o.shape[0],dtype=torch.long),torch.tensor([len(t) for t in tg]),zero_infinity=True,reduction='none').mean()
        opt.zero_grad();l.backward();nn.utils.clip_grad_norm_(m.parameters(),2.);opt.step();sch.step();L+=l.item()
        with torch.no_grad():
            for k,v in m.state_dict().items():
                if v.dtype.is_floating_point:ema[k].mul_(.998).add_(v,alpha=.002)
                else:ema[k]=v.clone()
        if j==20 and ep==0:print(n,'batches',(time.time()-T)/21,'s each',flush=True)
    print(ep,'loss %.3f'%(L/n),int(time.time()-T),flush=True);torch.save(ema,out)
