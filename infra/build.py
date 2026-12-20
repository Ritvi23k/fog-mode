from pathlib import Path
import sys,json,shutil
import numpy as np
src=Path(__file__).resolve().parents[1]
out=src/".aws-sam/v5"
out.mkdir(exist_ok=True,parents=True)
shutil.copy(src/"infra/public.py",out)
sys.path.insert(0,str(src/"backend"))
import v5
m=v5._load()
n=len(m.models)
cols=np.zeros((n,110,6),np.int32)
borders=np.full(cols.shape,np.inf,np.float32)
values=np.zeros((n,110,64,4))
tmp=out.parent/'expert.json'
for i,c in enumerate(m.models):
    c.save_model(str(tmp),format='json')
    data=json.loads(tmp.read_text())
    assert len(data['oblivious_trees'])==110 and c.get_scale_and_bias()==(1.,[0.]*4)
    for j,t in enumerate(data['oblivious_trees']):
        for k,s in enumerate(t['splits'] or []):
            assert s['split_type']=='FloatFeature'
            cols[i,j,k]=s['float_feature_index']
            borders[i,j,k]=s['border']
        v=np.array(t['leaf_values']).reshape(-1,4)
        values[i,j,:len(v)]=v
np.savez(out/'trees.npz',cols=cols,borders=borders,values=values)
for f in ['app.py','tester.py','connection.py','connection_profiles.json','engine.py','provider.py','v5.py']:
    shutil.copy(src/'backend'/f,out)
(out/'models').mkdir(exist_ok=True)
for name in ['predict_v5.py','fog_offline_v5.zip']:
    shutil.copy(src/'backend/models'/name,out/'models')
shutil.copytree(src/'frontend/dist',out/'dist',dirs_exist_ok=True)
shutil.copy(src/'research/data/timetables.sqlite',out)
p=out/'tester.py'
p.write_text(p.read_text().replace("Path(__file__).resolve().parents[1] / 'research/data'","Path(__file__).resolve().parent"))
p=out/'models/predict_v5.py'
s=p.read_text().replace('from catboost import CatBoostClassifier','')
s=s[:s.index('def probabilities')]+'''
def probabilities(models,x,temperature=1.0):
    cols,borders,values=models
    expert,tree=np.indices(cols.shape[:2])
    def predict(row):
        leaves=(row[cols]>borders) @ (1 << np.arange(6))
        logits=values[expert,tree,leaves].sum(axis=1)
        exp=np.exp(logits-logits.max(axis=1,keepdims=True))
        return (exp/exp.sum(axis=1,keepdims=True)).mean(axis=0)
    p=np.maximum(np.array([predict(row) for row in x]),1e-12)**(1/temperature)
    return p/p.sum(axis=1,keepdims=True)

class FogV5(OfflineModel):
    def __init__(self,archive):
        super().__init__(archive)
        with np.load(Path(__file__).resolve().parents[1]/'trees.npz') as data:
            self.models=tuple(data[k] for k in ('cols','borders','values'))
'''
p.write_text(s)
ns={}
exec(s,ns)
x=np.random.default_rng(5).normal(size=(64,26)).astype('f')*50
from models.predict_v5 import probabilities
np.testing.assert_allclose(probabilities(m.models,x),ns['probabilities']((cols,borders,values),x),atol=1e-10)
print('64 parity checks passed')
