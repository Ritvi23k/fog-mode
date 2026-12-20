import torch
from torch import nn
import math
device=torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print('Running on',device)
EPOCHS=5
SEED=517

def batches():
    for path in shards:
        with ZipFile(path) as z:
            yield np.load(io.BytesIO(z.read('samples.npy')),allow_pickle=False)

def load_training(all_folds):
    blocks=[]
    for data in batches():
        if not all_folds: data=data[data[:,-1]<WINTER]
        if len(data): blocks.append(data)
    a=np.concatenate(blocks)
    del blocks
    if not all_folds: assert a[:,-1].max()<WINTER
    assert np.isfinite(a).all()
    print('Calibration rows',len(a),'folds',np.unique(a[:,-1]))
    return a

def fit(all_folds=False):
    torch.manual_seed(SEED)
    a=load_training(all_folds)
    # The network learns an adjustment to the train-stop median in units of 15 min.
    y=torch.from_numpy((a[:,-3]-a[:,5])/15).to(device)
    x=torch.from_numpy(transform(a[:,:-3])).to(device)
    del a
    net=nn.Sequential(nn.Linear(22,48),nn.ReLU(),nn.Linear(48,24),nn.ReLU(),nn.Linear(24,1)).to(device)
    opt=torch.optim.AdamW(net.parameters(),lr=0.003)
    for epoch in range(EPOCHS):
        total=torch.zeros((),device=device)
        for ix in torch.randperm(len(y),device=device).split(4096):
            pred=net(x[ix]).flatten()
            loss=(pred-y[ix]).abs().mean()
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            total+=loss.detach()*len(ix)
        value=float(total)*15/len(y)
        assert math.isfinite(value)
        print(f'Epoch {epoch+1} | training MAE {value:.2f} minutes')
    return net.eval().cpu()

@torch.inference_mode()
def evaluate(net):
    # Once per training run. Do not select epochs or parameters on the test set.
    net=net.to(device)
    sums=defaultdict(lambda:np.zeros(7,dtype=np.float64))
    for a in batches():
        a=a[a[:,-1]==WINTER]
        if not len(a): continue
        x=torch.from_numpy(transform(a[:,:-3])).to(device)
        pred=a[:,5]+15*net(x).flatten().cpu().numpy()
        y=a[:,-3]
        err=np.abs(y-pred)
        for k,name in enumerate(KINDS):
            for group,mask in [(name,a[:,-2]==k),(name+'_no_station_history',(a[:,-2]==k)&(a[:,4]==0))]:
                e=err[mask].astype(float)
                sums[group]+=np.array([len(e),e.sum(),np.abs(y[mask]).sum(dtype=float),
                     np.abs(y[mask]-a[mask,5]).sum(dtype=float),(e<=15).sum(),(e<=30).sum(),
                     (pred[mask]-y[mask]).sum(dtype=float)])
    net.cpu()
    report={}
    for key,(n,err,baseline,hist,m15,m30,bias) in sums.items():
        if n:
            report[key]=dict(rows=int(n),mae=err/n,on_time_mae=baseline/n,history_mae=hist/n,
                             within15_pct=m15*100/n,within30_pct=m30*100/n,bias=bias/n)
    assert set(KINDS)<=report.keys()
    print(json.dumps(report,indent=2,allow_nan=False))
    return report

evaluation_model=fit(False)
metrics=evaluate(evaluation_model)
