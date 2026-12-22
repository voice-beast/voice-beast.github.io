import torch,numpy as np,json,struct,sys;from net import *;from texts import VOC,ZH
from feat import FB
m=Net(len(VOC));m.load_state_dict(torch.load(sys.argv[1]));m.eval()
def fuse(c,b):  # conv+bn -> w,bias
    g=(b.weight/torch.sqrt(b.running_var+b.eps));return (c.weight*g[:,None,None]).detach().numpy(),(b.bias-b.running_mean*g).detach().numpy()
L=[('c1',)+fuse(m.c1,m.n1),('c2',)+fuse(m.c2,m.n2)]
for i,b in enumerate(m.bl):L+=[(f'd{i}',)+fuse(b.dw,b.b1),(f'p{i}',)+fuse(b.p1,b.b2),(f'q{i}',)+fuse(b.p2,b.b3)]
L.append(('o',m.o.weight.detach().numpy(),m.o.bias.detach().numpy()))
buf=b'';H=[]
for n,w,b in L:
    s=np.abs(w).reshape(len(w),-1).max(1)/127+1e-12;q=np.round(w/s[:,None,None]).astype(np.int8)
    f=np.concatenate([s,b]).astype(np.float32).tobytes();buf+=b'\0'*(-len(buf)%4);H.append([n,list(w.shape),len(buf)]);buf+=f+q.tobytes()
h=json.dumps({'v':1,'voc':VOC,'bl':[[b.k,b.d,b.la] for b in m.bl],'L':H},ensure_ascii=False).encode();h+=b' '*(-len(h)%4)
open(sys.argv[2],'wb').write(b'VBK1'+struct.pack('<I',len(h))+h+buf);print(len(buf)+len(h))
