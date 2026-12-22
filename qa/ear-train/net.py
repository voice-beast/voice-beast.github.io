import torch,torch.nn as nn,torch.nn.functional as F
class B(nn.Module):
    def __init__(s,c,k,d,la):
        super().__init__();s.k,s.d,s.la=k,d,la;s.dw=nn.Conv1d(c,c,k,dilation=d,groups=c,bias=False);s.b1=nn.BatchNorm1d(c);s.p1=nn.Conv1d(c,c,1,bias=False);s.b2=nn.BatchNorm1d(c);s.p2=nn.Conv1d(c,c,1,bias=False);s.b3=nn.BatchNorm1d(c)
    def forward(s,x):
        R=s.la*s.d;L=(s.k-1)*s.d-R;y=s.b1(s.dw(F.pad(x,(L,R))));y=F.relu(s.b2(s.p1(y)));return F.relu(x+s.b3(s.p2(y)))
class Net(nn.Module):
    def __init__(s,V,c=144):
        super().__init__();s.c1=nn.Conv1d(40,c,5,stride=2,bias=False);s.n1=nn.BatchNorm1d(c);s.c2=nn.Conv1d(c,c,5,stride=2,groups=c,bias=False);s.n2=nn.BatchNorm1d(c)
        s.bl=nn.ModuleList([B(c,5,1,2),B(c,5,1,2),B(c,7,1,1),B(c,7,1,0),B(c,7,2,0),B(c,7,1,0),B(c,7,2,0),B(c,7,1,0)]);s.o=nn.Conv1d(c,V,1)
    def forward(s,x):  # B,40,T
        x=F.relu(s.n1(s.c1(F.pad(x,(4,0)))));x=F.relu(s.n2(s.c2(F.pad(x,(4,0)))))
        for i,b in enumerate(s.bl):
            x=b(x)
            if s.training and i%2:x=F.dropout(x,.1)
        return s.o(x)
