import numpy as np
SR=16000;W=400;H=160;NF=512;NM=40
def melfb():
    m=lambda f:2595*np.log10(1+f/700);i=lambda m:700*(10**(m/2595)-1)
    p=i(np.linspace(m(60),m(7600),NM+2));b=np.arange(NF//2+1)*SR/NF;F=np.zeros((NM,NF//2+1))
    for k in range(NM):
        F[k]=np.maximum(0,np.minimum((b-p[k])/(p[k+1]-p[k]),(p[k+2]-b)/(p[k+2]-p[k+1])))
    return F.astype(np.float32)
FB=melfb();WIN=np.hanning(W+1)[:W].astype(np.float32)
def feats(x):
    n=(len(x)-W)//H+1;f=np.lib.stride_tricks.sliding_window_view(x,W)[::H][:n]*WIN
    P=np.abs(np.fft.rfft(f,NF))**2;return ((np.log(P@FB.T+1e-4)+2)/4).astype(np.float32)
