import sys;from ev import *
m=Net(len(VOC));m.load_state_dict(torch.load(sys.argv[1]));m.eval();S=pickle.load(open('set.pkl','rb'))
y=np.concatenate([pad(S['zh',46,n])[0] for n in(3,7,21)]+[pad(S['en',3 if ('en',3,1) in S else 5,n])[0] for n in(4,8,27)]).astype(np.float32);y.tofile('/tmp/t.f32')
torch.log_softmax(m(torch.tensor(feats(y).T)[None])[0].T,1).detach().numpy().astype(np.float32).tofile('/tmp/t.out')
