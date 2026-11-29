import json, warnings, numpy as np
import spikeinterface.core as sc, spikeinterface.preprocessing as spre
from spikeinterface.preprocessing import apply_preprocessing_pipeline
D = json.load(open('data/meta_dump.json')); L = D['an_state']['pipeline_list']
ids = [int(x) for x in json.loads(dict((r['k'], r['v']) for r in [g for g in D['an_meta'] if g['title']=='Provenance'][0]['rows'])['kwargs.recording.kwargs.recording.kwargs.channel_ids'])]
raw = sc.BinaryRecordingExtractor(file_paths=['/home/claude/work/proto/analysis/data/culture_01.raw'], sampling_frequency=10110.09, num_channels=144, dtype='int16', channel_ids=ids, gain_to_uV=0.1, offset_to_uV=0.0)
cr = spre.common_reference(spre.bandpass_filter(raw, freq_min=300, freq_max=3000), operator='median')
with warnings.catch_warnings(record=True) as W:
    warnings.simplefilter('always'); reb = apply_preprocessing_pipeline(raw, L)
a = {k: v for k, v in reb.to_dict()['kwargs'].items() if k != 'recording'}; b = {k: v for k, v in cr.to_dict()['kwargs'].items() if k != 'recording'}
print(type(reb).__name__, a == b, a, b, [str(w.message)[:120] for w in W])
pa = reb.get_parent().to_dict()['kwargs']; print({k: v for k, v in pa.items() if k != 'recording'})
z = sc.NumpyRecording([np.zeros((3000, 4), np.float32)], sampling_frequency=30000.0)
with warnings.catch_warnings(record=True) as W:
    warnings.simplefilter('always'); r2 = apply_preprocessing_pipeline(z, [{'name': 'bandpass_filter', 'kwargs': {'freq_min': 500, 'freq_max': 2000}}])
print('kwargs form at 30 kHz:', {k: v for k, v in r2.to_dict()['kwargs'].items() if k != 'recording'}, [str(w.message)[:120] for w in W])
import inspect; print(inspect.signature(spre.bandpass_filter))
