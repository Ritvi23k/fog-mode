import hashlib,json
from pathlib import Path
base=Path(__file__).resolve().parent
v4=base.parent/'offline_v4'
old=json.loads((base.parent/'Fog_Mode_Offline_v4.ipynb').read_text())
def read(folder,name):
    return (folder/(name+'.py')).read_text()
cells=[]
def add(s,kind='code'):
    cell=dict(cell_type=kind,id=f'v5-{len(cells):02}',metadata={},source=s.strip().splitlines(True))
    if kind=='code':
        cell.update(outputs=[],execution_count=None)
        if not s.startswith('%'): compile(s,cell['id'],'exec')
    cells.append(cell)
def md(s):add(s,'markdown')
def digest(s):return hashlib.sha256(s.encode()).hexdigest()

md("""# Fog Mode V5 · Minutes and delay probabilities
**12,935 train files • 204,074,293 raw rows • no live API**

1. Select a GPU runtime if available, then choose **Runtime → Run all**. Accept the Google Drive prompt. Optional: add a Colab secret named `HF_TOKEN` for authenticated public dataset downloads.
2. A compatible **My Drive / FogMode_Offline_v4 / fog_offline_v4.zip** supplies V4's point model. If absent, V5 automatically trains its own V4 component. Your original files stay untouched.
3. This run downloads about 34.7 GB from the [pinned training snapshot](https://huggingface.co/datasets/jananisrik/indian-railways-runs/tree/3db278dd078a1d1f9965bcadd830d72c76f7f8dc). V4's sampled checkpoints omit geography and most classifier labels. Allow several GB of free space on both Drive and the runtime. Processing can span sessions. Use one runtime at a time and rerun all cells after reconnecting.
4. Download **My Drive / FogMode_Offline_v5 / fog_offline_v5.zip** once the final verification passes. No additional model upload is required.

The combined predictor returns V4's signed minute estimate and CatBoost's probabilities for **≤10, >10–30, >30–60 and >60 minutes** of delay. Early arrivals count in the first band. Predictions are independent at each scheduled stop. These probabilities describe one stop, not whether a connection will be missed.""")
add('%pip -q install "catboost==1.2.8"')
add(''.join(old['cells'][1]['source']).replace('FogMode_Offline_v4','FogMode_Offline_v5').replace('fog_offline_work','fog_v5_work')+"""
V4_PATH=ROOT.parent/'FogMode_Offline_v4'/'fog_offline_v4.zip'
print('Existing V4 found:',V4_PATH.is_file())""")
md("""## Verify the training source
Each CSV is verified against its pinned Git or large-file checksum. A rate limit pauses downloads. Errors stop the batch rather than silently reducing coverage.""")
add(''.join(old['cells'][3]['source']))
md("""## Shared prediction inputs
Both outputs use scheduled IST time, event type and past delay histories by train, station, season, month, weekday, hour and preceding halt. CatBoost also receives historical station latitude, longitude, distance along the route and distance since the preceding scheduled stop. Locations use medians of earlier records for the same train and station. Missing values use −1. No current-run actual times, live locations, or recursively predicted delays are used.""")
api=read(v4,'predict').replace('Only NumPy and the Python standard library.', 'Requires NumPy and CatBoost.')+'\n'+read(base,'predict')
add("PREDICT_SOURCE = r'''"+api+"'''\nexec(PREDICT_SOURCE)")
md("""## Construct dated observations
Only confirmed, timestamped arrivals and departures qualify. Intermediate departures require positive scheduled dwell. Actual times create labels only. V4 and V5 share the eligibility rules. Histories are frozen before each fold. The earliest block has no prior records. The neural calibration sample keeps V4's original limits. Every eligible event goes to the final CatBoost fit.""")
prep=read(v4,'prepare').split('def prepare(')[0]
add(prep)
md("""## Process and checkpoint the full snapshot
This is usually the slowest cell. It saves each group of 32 files to Drive. When resuming it checks the saved groups and copies valid ones to local disk. If you change feature code, use a new checkpoint folder or change PREP_ID.""")
data=read(base,'data')
add('PREP_ID='+repr(digest(api+prep+data))+'\n'+data)
md("""## Train CatBoost and evaluate unseen winter journeys
The evaluation classifiers fit on records available before September 2025. September–November 2025 is reserved for temperature scaling. The untouched test covers December 2025 through February 2026. Journeys stay together by origin date. Reports crossing a split boundary enter only the final fit.

To bound RAM, train one four-class CatBoost model per group of shuffled train files and average their probabilities. Each fitted model is checkpointed. GPU failures fall back to CPU. Uniform evaluation samples are limited to 65,000 calibration and 150,000 winter events. Accuracy is exact band accuracy. Lower log loss and lower Brier score are better. The baseline always predicts the fitting period's overall class proportions. Compare the predicted and observed fraction over 30 minutes as well. A good average does not guarantee performance on individual routes.""")
training=read(base,'train')
add('TRAIN_ID='+repr(digest(training)[:12])+'\n'+training)
md("""## Prepare V4 compatibility
The original minute estimator uses a separate pre-December 2025 fit for evaluation. Its scores are not directly comparable to classification accuracy. The production network is either imported from the matching V4 archive or rebuilt from the same histories. The outputs run side by side to avoid feeding in-sample point forecasts into CatBoost.""")
v4train=read(v4,'train').split('evaluation_model=')[0]
v4train=v4train[:v4train.index('def batches():')]+'''def batches():
    for path,_ in files:
        parts=[]
        for a in arrays(path):
            v=a[a[:,29]==1]
            if len(v): parts.append(np.column_stack((v[:,:22],v[:,26:29])))
        if parts: yield np.concatenate(parts)

'''+v4train[v4train.index('def load_training'):]
pid=digest(''.join(read(v4,k) for k in ['predict','prepare','shards']))
add('V4_PREP='+repr(pid)+"""
V4_SIGNATURE=hashlib.sha256((rev+digest+str(BOUNDS)+str(32)+V4_PREP).encode()).hexdigest()
row_count=sum(meta['rows'] for _,meta in files)
"""+v4train)
md("""## Refit, combine and verify
The final classifiers include all eligible events, including winter. They reuse the temperature learned on earlier journeys. The winter metrics describe the separate evaluation fit. Check calibration again on later data before using probabilities for decisions. The ZIP includes the point network, CatBoost models, station histories, inference code, source metadata and both evaluations. Example predictions below check export consistency only.""")
add(read(base,'export'))
md("""## Finished
Download **fog_offline_v5.zip** from the folder printed above. Keep it zipped. The 18 November–December 2026 journeys already used for the earlier benchmark are outside this dataset. They can compare V4 and V5 after export. Keep a fresh holdout for future tuning.""")
nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(name='python3',display_name='Python 3'),language_info=dict(name='python'),accelerator='GPU',colab=dict(name='Fog_Mode_Offline_v5.ipynb')),cells=cells)
(base.parent/'Fog_Mode_Offline_v5.ipynb').write_text(json.dumps(nb,indent=1,ensure_ascii=False)+'\n')
