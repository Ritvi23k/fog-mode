"""Assemble a standalone Colab notebook, including the lightweight predictor source."""
import hashlib
import json
from pathlib import Path

root=Path(__file__).resolve().parent
def read(name):
    return (root/(name+'.py')).read_text()
cells=[]
def add(source,kind='code'):
    c=dict(cell_type=kind,metadata={},id=f'offline-{len(cells):02}',source=source.strip().splitlines(True))
    if kind=='code': c.update(outputs=[],execution_count=None)
    cells.append(c)
def md(s):add(s,'markdown')

md("""# Fog Mode · Direct offline delay forecasts
**Full training run • 12,935 files • 204,074,293 source rows**

1. In Colab select a GPU runtime if available. CPU also works. Downloading and parsing are mostly network and CPU work.
2. Choose **Runtime → Run all** and authorize your Google Drive. Optional: grant Colab access to a secret named `HF_TOKEN` for authenticated Hugging Face downloads. Never paste a token into a cell.
3. If disconnected, run all cells again. Complete batches survive in **My Drive / FogMode_Offline_v4**. Use one runtime at a time. Allow several GB of free Drive space and temporary runtime disk. The source transfer is about 34.7 GB.
4. Wait for the final **Download this file** message. Only the combined ZIP is needed for the app.

The notebook downloads the [same public training revision](https://huggingface.co/datasets/jananisrik/indian-railways-runs/tree/3db278dd078a1d1f9965bcadd830d72c76f7f8dc) as the earlier models. No RailRadar, old weights, local files or previous training folders are needed. It leaves earlier projects untouched.""")
add("""from pathlib import Path
from google.colab import drive, userdata
drive.mount('/content/drive')
ROOT=Path('/content/drive/MyDrive/FogMode_Offline_v4')
LOCAL=Path('/content/fog_offline_work')
ROOT.mkdir(parents=True,exist_ok=True)
try:
    token=userdata.get('HF_TOKEN')
except Exception:
    token=None
print('Storage',ROOT,'Authenticated downloads',bool(token))""")
md("""## Check the pinned source
Check each file against its Git blob or large-file checksum. A failed download stops that batch instead of silently reducing coverage. A rate limit can pause progress for several minutes.""")
base=json.loads((root.parent/'Fog_Mode_Joint.ipynb').read_text())
download=''.join(base['cells'][2]['source']).split('assert original')[0].replace('import pandas as pd','import zipfile').replace('from torch import nn','')
add(download+"""
EXPECTED_FILES=12935
EXPECTED_ROWS=204074293
assert len(items)==EXPECTED_FILES
""")
md("""## Define the model inputs
Each query is independent. Use the train, target station, scheduled target time in IST, event type and preceding scheduled station. The model sees historical delay medians and report counts for the train, target, season, month, weekday and hour. The preceding station contributes only historical information. No model output or actual time from the current trip becomes an input.

A train without target history falls back to the train's event median, then zero. A small neural network learns corrections to that starting value. The three targets are arrival, intermediate departure and origin departure.""")
add("PREDICT_SOURCE = r"+chr(39)*3+read("predict")+chr(39)*3+"\nexec(PREDICT_SOURCE)")
md("""## Build labels and chronological examples
Only use reported events with dated timestamps. Departures need confirmation and intermediate departures need positive scheduled dwell. Skip duplicate sequence numbers. Compute signed delay from actual minus scheduled local time.

At each boundary, recompute history using only journeys, reports and scheduled events before that boundary. Features for 2023, 2024 and January–November 2025 train the evaluation network. Older records supply history. December 2025 through February 2026 is the untouched winter test for that fit. The final fit includes the winter and remaining 2026 folds. All eligible history through the snapshot contributes to the exported tables. Late reports can enter later histories, never earlier ones.

For manageable memory and to limit domination by frequent trains, the neural fit samples up to 64 observations per train, event and ordinary fold. The winter fold uses at most 192. These are sampled metrics, not a census of every stop.""")
add(read('prepare'))
md("""## Process the full dataset and checkpoint to Drive
This is usually the longest step. Each batch contains up to 32 files. The progress bar advances when the batch is saved or verified. Re-running checks the cache and skips valid batches. Do not delete the batch folder until the export is complete.""")
prep_id=hashlib.sha256((read('predict')+read('prepare')+read('shards')).encode()).hexdigest()
add('PREP_ID='+repr(prep_id)+'\n'+read('shards'))
md("""## Evaluate on unseen winter dates
Train a shared residual network with absolute-error loss. Lower MAE is better. Compare with predicting on time and with the historical median. Positive bias means predicting too much delay. Percentages show how often the error is within 15 and 30 minutes. Cold-start subsets have no previous train-station history for that event.

These scores use archived schedules for the target dates. They do not measure errors from substituting a different day's timetable or confirm a train operated. The old production model saw this winter, so comparing its scores here would be unfair. Keep the separate November–December 2026 test journeys out of this notebook.""")
add(read('train'))
md("""## Train the production model and verify the ZIP
Retrain from scratch on all chronological folds. Save the network, final histories, inference helper, source revision and winter metrics. The exported helper needs only NumPy. Check it against PyTorch for each target. This step does not replace any deployed model.""")
add(read('export'))
md("""## Finished
Download **My Drive / FogMode_Offline_v4 / fog_offline_v4.zip**. Keep it zipped. Test on the same frozen 18 later journeys before changing the app. The example predictions above verify the export format only. A zero report count means the training source had no eligible observations at that specific stop. In particular, 22436 at BSB uses the train-wide fallback.""")
nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(name='python3',display_name='Python 3'),language_info=dict(name='python'),accelerator='GPU',colab=dict(name='Fog_Mode_Offline_v4.ipynb')),cells=cells)
for c in cells:
    if c['cell_type']=='code':compile(''.join(c['source']),c['id'],'exec')
(root.parent/'Fog_Mode_Offline_v4.ipynb').write_text(json.dumps(nb,indent=1,ensure_ascii=False)+'\n')
