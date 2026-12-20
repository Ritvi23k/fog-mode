from catboost import CatBoostClassifier
from tempfile import TemporaryDirectory
from pathlib import Path

BANDS = ('early_or_up_to_10','over_10_to_30','over_30_to_60','over_60')
def risk_features(table, station, kind, scheduled, previous):
    geo=table.get('geo',{})
    lat,lon,km=geo.get(station,[-1,-1,-1])
    before=geo.get(previous,[-1,-1,-1])[2] if previous else -1
    segment=km-before if km>before>=0 and kind!=2 else -1
    return features(table,station,kind,scheduled,previous)+[lat,lon,km,segment]

def probabilities(models,x,temperature=1.0):
    # Equal votes per expert, followed by temperature scaling of the mixture.
    p=np.zeros((len(x),4),dtype=np.float64)
    for model in models:
        p+=model.predict_proba(x,thread_count=2)
    p=np.maximum(p/len(models),1e-12)**(1/temperature)
    return p/p.sum(axis=1,keepdims=True)

class FogV5(OfflineModel):
    def __init__(self,archive):
        super().__init__(archive)
        self.models=[]
        with ZipFile(archive) as z, TemporaryDirectory() as tmp:
            path=Path(tmp)/'expert.cbm'
            for i in range(self.meta['experts']):
                path.write_bytes(z.read(f'catboost/{i}.cbm'))
                self.models.append(CatBoostClassifier().load_model(str(path)))

    def predict(self,number,station,kind,scheduled_ist,previous=''):
        result=super().predict(number,station,kind,scheduled_ist,previous)
        if isinstance(scheduled_ist,str):
            scheduled_ist=datetime.fromisoformat(scheduled_ist)
        t=self.history(str(number).zfill(5))
        row=risk_features(t,station.upper(),KINDS.index(kind),scheduled_ist,previous.upper())
        p=probabilities(self.models,np.asarray([row],dtype=np.float32),self.meta['temperature'])[0]
        result.update(probabilities=dict(zip(BANDS,p.tolist())),over_30_minutes=float(p[2]+p[3]),
                      geo_available=row[-4]!=-1)
        return result
