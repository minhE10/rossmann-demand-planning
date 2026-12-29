"""Small PyTorch architecture experiments. Historical backtest, no final holdout."""
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional as F
from catboost import CatBoostRegressor
from .common import TRAIN_END, SEED, table
from .forecast import DAY, MATCH, score, panel, build_rows

CUT = TRAIN_END-42*DAY
L, H = 84, 14


class NHITS(nn.Module):
    def __init__(self):
        super().__init__()
        self.blocks = nn.ModuleList([
            nn.Sequential(nn.MaxPool1d(pool),nn.Flatten(),nn.Linear(L//pool,96),
                          nn.ReLU(),nn.Linear(96,96),nn.ReLU(),nn.Linear(96,L+knots))
            for pool,knots in [(7,2),(2,7),(1,14)]])

    def forward(self, history, calendar):
        residual = history.flip(1)
        forecast = history[:, -1:]
        for block in self.blocks:
            params = block(residual.unsqueeze(1))
            residual = residual-params[:,:L]
            forecast = forecast+F.interpolate(params[:,None,L:],size=H,mode='linear',align_corners=True)[:,0]
        return forecast


class PatchTST(nn.Module):
    def __init__(self):
        super().__init__()
        self.patch = nn.Linear(14,32)
        self.pos = nn.Parameter(torch.randn(1,11,32)*.02)
        self.encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(32,4,64,.1,activation='gelu',batch_first=True),2)
        self.head = nn.Sequential(nn.Flatten(),nn.Linear(11*32,H))

    def forward(self, history, calendar):
        return self.head(self.encoder(self.patch(history.unfold(1,14,7))+self.pos))


class GRN(nn.Module):
    def __init__(self,d):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d,d),nn.ELU(),nn.Linear(d,2*d),nn.GLU())
        self.norm = nn.LayerNorm(d)

    def forward(self,x):
        return self.norm(x+self.net(x))


class TFT(nn.Module):
    """Single series type, gated variable selection and causal one-head attention."""
    def __init__(self,d=16):
        super().__init__()
        self.proj = nn.Parameter(torch.randn(6,d)*.2)
        self.bias = nn.Parameter(torch.randn(6,d)*.1)
        self.selection = nn.Sequential(nn.Linear(6,d),nn.ELU(),nn.Linear(d,6),nn.Softmax(-1))
        self.enc = nn.LSTM(d,d,batch_first=True)
        self.dec = nn.LSTM(d,d,batch_first=True)
        self.gate = nn.Sequential(nn.Linear(d,2*d),nn.GLU())
        self.enrich = GRN(d)
        self.attn = nn.MultiheadAttention(d,1,batch_first=True)
        self.head = nn.Sequential(GRN(d),nn.Linear(d,1))

    def forward(self,history,calendar):
        values = torch.cat([F.pad(history,(0,H)).unsqueeze(-1),calendar],-1)
        emb = values.unsqueeze(-1)*self.proj+self.bias
        x = (emb*self.selection(values).unsqueeze(-1)).sum(2)
        a,state = self.enc(x[:,:L])
        b,_ = self.dec(x[:,L:],state)
        enriched = self.enrich(x+self.gate(torch.cat([a,b],1)))
        mask = torch.ones(H,L+H,dtype=torch.bool,device=x.device).triu(L+1)
        context,_ = self.attn(enriched[:,L:],enriched,enriched,attn_mask=mask,need_weights=False)
        return self.head(context+enriched[:,L:]).squeeze(-1)


def windows(frame):
    series = []
    for store,g in frame.groupby('Store',sort=True):
        y = g.Sales.to_numpy()
        angle = g.DayOfWeek.to_numpy()*2*np.pi/7
        cal = np.column_stack([g.Open,g.Promo,g.SchoolHoliday,np.sin(angle),np.cos(angle)])
        for i in np.flatnonzero(g.Date.dt.weekday.to_numpy()==4):
            if i>=L-1 and i+H<len(y):
                start = i-L+1
                series.append((store,g.Date.iloc[i],y[start:i+1],cal[start:i+1+H],y[i+1:i+1+H]))
    ids,dates,hist,cal,labels = zip(*series)
    x,c,y = [torch.tensor(np.stack(a),dtype=torch.float32) for a in (hist,cal,labels)]
    m = x.mean(1,keepdim=True)
    sd = x.std(1,keepdim=True).clamp_min(1)
    return pd.DatetimeIndex(dates),np.array(ids),(x-m)/sd,c,(y-m)/sd,m,sd


def run():
    torch.set_num_threads(2)
    frame = panel()
    frame = frame[frame.Date<=TRAIN_END]
    dates,ids,x,c,y,m,sd = windows(frame)
    train = torch.tensor(np.flatnonzero(dates+14*DAY<=CUT))
    origins = pd.date_range(CUT,periods=3,freq='14D')
    test = torch.tensor(np.flatnonzero(dates.isin(origins)))
    rows = build_rows(frame)
    fit = rows[(rows.OriginDate<=CUT-14*DAY)&(rows.Open==1)]
    out = rows[rows.OriginDate.isin(origins)].copy()
    assert np.array_equal(out.Store.to_numpy(),np.repeat(ids[test.numpy()],H))
    assert np.array_equal(out.OriginDate.to_numpy(),np.repeat(dates[test.numpy()],H))
    np.testing.assert_allclose(out.Sales,(y[test]*sd[test]+m[test]).flatten(),atol=.005)
    cat = CatBoostRegressor(iterations=450,depth=7,learning_rate=.065,l2_leaf_reg=3,
                            random_seed=SEED,thread_count=2,verbose=False,allow_writing_files=False)
    out['CatBoost'] = np.maximum(0,cat.fit(fit[MATCH],fit.Sales).predict(out[MATCH]))*out.Open
    out['Median'] = out.weekday_promo*out.Open
    logs = []
    for cls in [NHITS,PatchTST,TFT]:
        torch.manual_seed(SEED)
        model = cls()
        opt = torch.optim.AdamW(model.parameters(),lr=.002)
        for epoch in range(12):
            losses = []
            for idx in train[torch.randperm(len(train))].split(128):
                opt.zero_grad()
                loss = ((model(x[idx],c[idx])-y[idx]).abs()*c[idx,L:,0]).sum()/c[idx,L:,0].sum()
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(),1.)
                opt.step()
                losses.append(loss.item())
            logs.append(dict(model=cls.__name__,epoch=epoch+1,loss=np.mean(losses)))
        model.eval()
        with torch.no_grad():
            pred = (model(x[test],c[test])*sd[test]+m[test]).clamp_min(0)
        out[cls.__name__] = pred.numpy().flatten()*out.Open
        print(cls.__name__,score(out,cls.__name__),flush=True)
    names = ['CatBoost','Median','NHITS','PatchTST','TFT']
    table(pd.DataFrame(logs),'r3_training.csv')
    table(out[['Store','OriginDate','TargetDate','Sales','Open']+names],'r3_neural_predictions.csv')
    print(table(pd.DataFrame([score(out,name) for name in names]),'r3_neural.csv'))


if __name__=='__main__':
    run()
