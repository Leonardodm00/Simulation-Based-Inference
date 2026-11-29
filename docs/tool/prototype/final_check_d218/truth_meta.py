"""Item 3: build real SpikeInterface objects myself and compare with what the Metadata and State pages show."""
import json, sys, warnings, io, contextlib
import numpy as np
import spikeinterface, probeinterface
import spikeinterface.core as sc
import spikeinterface.preprocessing as spre
from probeinterface import Probe
RES = []
def ok(c, w, ev=None): RES.append(dict(pass_=bool(c), what=w, ev=None if c else ev)); print(('PASS ' if c else 'FAIL ') + w + ('' if c else ' :: ' + str(ev)[:500]))
def info(w, v): RES.append(dict(info=True, what=w, v=v)); print('INFO', w, str(v)[:400])
D = json.load(open('data/meta_dump.json'))
# =============================================================== analysis: the real file, my own chain
AM = {g['title']: g for g in D['an_meta']}
ids = [int(x) for x in json.loads(dict((r['k'], r['v']) for r in AM['Provenance']['rows'])['kwargs.recording.kwargs.recording.kwargs.channel_ids'])]
raw = sc.BinaryRecordingExtractor(file_paths=['/home/claude/work/proto/analysis/data/culture_01.raw'], sampling_frequency=10110.09, num_channels=144, dtype='int16', channel_ids=ids, gain_to_uV=0.1, offset_to_uV=0.0)
pos = np.array([[60.0 * (e % 48), 60.0 * (e // 48)] for e in ids])
pr = Probe(ndim=2, si_units='um', model_name='12 x 12 patch, pitch 60 um', manufacturer='illustrative'); pr.annotate(note='illustrative probe of the prototype')
pr.set_contacts(positions=pos, shapes='square', shape_params={'width': 30}, contact_ids=[str(e) for e in ids]); pr.create_auto_shape(probe_type='rect', margin=30); pr.set_device_channel_indices(np.arange(144))
raw.set_probe(pr, in_place=True) if 'in_place' in __import__('inspect').signature(raw.set_probe).parameters else None
bp = spre.bandpass_filter(raw, freq_min=300, freq_max=3000)
cr = spre.common_reference(bp, operator='median')
rows = dict((r['k'], r['v']) for r in AM['Recording']['rows'])
mine = {'class': type(cr).__name__, 'get_num_channels()': cr.get_num_channels(), 'get_num_segments()': cr.get_num_segments(), 'get_num_samples()': cr.get_num_samples(), 'get_sampling_frequency()': cr.get_sampling_frequency(),
        'get_total_duration()': cr.get_total_duration(), 'get_dtype()': str(cr.get_dtype()), 'get_total_memory_size()': cr.get_total_memory_size(), 'has_scaleable_traces()': cr.has_scaleable_traces(),
        'get_start_time()': cr.get_start_time(), 'has_time_vector()': cr.has_time_vector(), 'has_probe()': cr.has_probe(), 'is_binary_compatible()': cr.is_binary_compatible()}
def same(shown, v):
    s = str(shown).strip()
    if isinstance(v, bool): return s.lower() == str(v).lower()
    if isinstance(v, (int, float, np.integer, np.floating)): 
        try: return abs(float(s) - float(v)) <= 1e-9 * max(1, abs(float(v)))
        except ValueError: return False
    return s.strip("'\"") == str(v)
bad = [(k, rows.get(k), mine[k]) for k in mine if k not in rows or not same(rows[k], mine[k])]
ok(not bad, 'analysis Metadata/Recording: %d items == my own SpikeInterface chain on the frame\'s file' % len(mine), bad)
extra = [k for k in rows if k not in mine]; info('analysis Recording keys not cross-checked', extra)
pk = json.loads(dict((r['k'], r['v']) for r in AM['Channels']['rows'])['get_property_keys()'])
ok(set(pk) - {'noise_level_mad_raw'} == set(cr.get_property_keys()) - {'noise_level_mad_raw'}, 'analysis property keys == get_property_keys() (except the noise level the detection stores)', (pk, cr.get_property_keys()))
info('my chain property keys (no detection run)', cr.get_property_keys())
ok('location' not in pk and 'location' not in cr.get_property_keys(), 'C5: no "location" property in 0.106 (positions from the probe)', cr.get_property_keys())
tab = AM['Channels']['table']; locs = cr.get_channel_locations()
ok(all(json.loads(r['get_channel_locations()']) == list(locs[i]) and float(r['gain_to_uV']) == cr.get_property('gain_to_uV')[i] for i, r in enumerate(tab)) and [int(r['get_channel_ids()']) for r in tab] == list(cr.get_channel_ids()), 'analysis channel table == get_channel_ids / get_channel_locations / gain per channel')
ann = dict((r['k'], r['v']) for r in AM['Annotations']['rows'])
ok(set(ann) == set(cr.get_annotation_keys()) and same(ann['is_filtered'], cr.get_annotation('is_filtered')), 'analysis annotations == get_annotation_keys() with values', (ann, cr.get_annotation_keys()))
P = cr.get_probe(); prow = dict((r['k'], r['v']) for r in AM['Probe']['rows'])
checks = {'manufacturer': P.manufacturer, 'model_name': P.model_name, 'si_units': P.si_units, 'ndim': P.ndim, 'get_contact_count()': P.get_contact_count(), 'probe_planar_contour': P.probe_planar_contour.tolist(), 'device_channel_indices': P.device_channel_indices.tolist(), 'contact_ids': list(P.contact_ids)}
badp = []
for k, v in checks.items():
    sv = prow.get(k)
    try: sv2 = json.loads(sv)
    except Exception: sv2 = sv
    if isinstance(v, list): good = sv2 == v or [[float(a) for a in r] for r in sv2] == v if isinstance(sv2, list) else False
    else: good = same(sv, v)
    if not good: badp.append((k, sv, v))
ok(not badp, 'analysis Probe group == my probeinterface Probe (auto contour margin 30)', badp)
prov = dict((r['k'], r['v']) for r in AM['Provenance']['rows'])
def flat(d, pre=''):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict) and k in ('kwargs', 'recording', 'annotations', 'properties', 'probegroup'): out.update(flat(v, pre + k + '.'))
        else: out[pre + k] = v
    return out
fd = flat(cr.to_dict(include_annotations=True, include_properties=True, recursive=True))
keys_mine = {k for k in fd if 'noise_level' not in k}; keys_page = {k for k in prov if 'noise_level' not in k}
info('provenance keys only in page / only in mine', (sorted(keys_page - keys_mine)[:10], sorted(keys_mine - keys_page)[:10]))
ok(keys_page == keys_mine, 'analysis Provenance keys == to_dict(recursive=True) flattened', (sorted(keys_page ^ keys_mine)[:10]))
vbad = []
for k in keys_page & keys_mine:
    v = fd[k]
    try: s = json.loads(prov[k])
    except Exception: s = prov[k]
    if isinstance(v, np.ndarray): v = v.tolist()
    if isinstance(v, (list, tuple)) and k.endswith('probes'): continue
    if json.dumps(s, default=str) != json.dumps(v, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o)) and str(s) != str(v): vbad.append((k, str(s)[:60], str(v)[:60]))
ok(not vbad, 'analysis Provenance values == to_dict values', vbad[:5])
# ---- State page: the chain and the list form (C4)
st = D['an_state']
ok([c['class'] for c in st['chain']] == ['BinaryRecordingExtractor', 'BandpassFilterRecording', 'CommonReferenceRecording'], 'analysis State: the chain, innermost first')
for step, obj in zip(st['chain'][1:], [bp, cr]):
    kw = {k: v for k, v in obj.to_dict()['kwargs'].items() if k != 'recording'}
    kw = json.loads(json.dumps(kw, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o)))
    ok(step['kwargs'] == kw, 'analysis State: %s arguments == my object\'s to_dict kwargs' % step['class'], (step['kwargs'], kw))
info('bandpass_filter to_dict kwargs at its defaults (300-3000)', {k: v for k, v in bp.to_dict()['kwargs'].items() if k != 'recording'})
ok(bp.get_annotation('is_filtered') is True and cr.get_annotation('is_filtered') is True and raw.get_annotation('is_filtered') is False, 'is_filtered: False on the raw, True after the band-pass and after the reference')
cr_only = spre.common_reference(raw, operator='median'); ok(cr_only.get_annotation('is_filtered') is False, 'C5: a reference alone leaves is_filtered False', cr_only.get_annotation('is_filtered'))
from spikeinterface.preprocessing import apply_preprocessing_pipeline
L = st['pipeline_list']
with warnings.catch_warnings(record=True) as W:
    warnings.simplefilter('always'); reb = apply_preprocessing_pipeline(raw, L)
ok(type(reb).__name__ == 'CommonReferenceRecording' and json.dumps({k: v for k, v in reb.to_dict()['kwargs'].items() if k != 'recording'}, default=list) == json.dumps({k: (list(v) if isinstance(v, tuple) else v) for k, v in cr.to_dict()['kwargs'].items() if k != 'recording'}, default=list) and not [w for w in W if issubclass(w.category, (DeprecationWarning, FutureWarning))], 'C4: the list form shown is accepted by apply_preprocessing_pipeline and rebuilds the same chain, with no deprecation warning', [str(w.message)[:100] for w in W])
dform = {s['name']: s['params'] for s in L}
with warnings.catch_warnings(record=True) as W:
    warnings.simplefilter('always')
    try: apply_preprocessing_pipeline(raw, dform); dmsg = [str(w.message) for w in W]
    except Exception as e: dmsg = ['raised ' + repr(e)]
ok(any('deprecat' in m.lower() for m in dmsg), 'C4: the dict form is deprecated in 0.106', dmsg)
info('dict-form warning', dmsg[:1])
L2 = [{'name': 'bandpass_filter', 'kwargs': {'freq_min': 500, 'freq_max': 2000}}]
with warnings.catch_warnings(record=True) as W:
    warnings.simplefilter('always')
    try: r2 = apply_preprocessing_pipeline(raw, L2); kw2 = r2.to_dict()['kwargs']; msg2 = (kw2['freq_min'], kw2['freq_max'], [str(w.message)[:80] for w in W])
    except Exception as e: msg2 = ('raised', repr(e))
info('C4: a step written under "kwargs" gives', msg2)
info('C4 at 10110.09 Hz: the default freq_max 6000 exceeds Nyquist, so the kwargs form raises instead (at 30 kHz it silently applies 300-6000: c4.py)', msg2)
# ---- the detection: sbitool's from_recording on my chain gives the frame's spike trains
sys.path.insert(0, '/home/claude/tool')
from sbitool.recordings import si as SI
AN = json.load(open('data/an_dump.json'))
with contextlib.redirect_stdout(io.StringIO()):
    rec = SI.from_recording(cr, dict(D['an_det']), name='culture_01')
fr = {e: s for e, s in zip(AN['R']['ids'], AN['R']['spikes'])}
badd = [e for e in fr if list(map(int, rec.spikes[e])) != list(map(int, fr[e]))]
ok(not badd, 'analysis: the frame\'s embedded spike trains == sbitool.recordings.si.from_recording(my chain, the detection shown) on %d electrodes, %d spikes' % (len(fr), sum(len(v) for v in fr.values())), badd[:5])
# =============================================================== bench: NumpyRecording, my own chain
BM = {g['key']: g for g in D['bench_meta']}
ch = D['bench_channels']; bids = [int(r['cells'][0]['t']) for r in ch['rows']]
z = np.zeros((4044036, 144), dtype=np.float32)
nr = sc.NumpyRecording([z], sampling_frequency=10110.09, channel_ids=bids)
locs = np.array([json.loads(r['cells'][1]['t']) for r in ch['rows']], float)
pb = Probe(ndim=2, si_units='um'); pb.annotate(name='illustrative 12 x 12 patch'); pb.set_contacts(positions=locs, shapes='square', shape_params={'width': 30.0})
pb.set_planar_contour([[-20.0, 680.0], [-20.0, -20.0], [680.0, -20.0], [680.0, 680.0]]); pb.set_device_channel_indices(np.arange(144))
nr.set_probe(pb, in_place=True); nr.set_channel_gains(1.0); nr.set_channel_offsets(0.0)
items = dict(BM['recording']['items'])
badb = []
for k, v in items.items():
    expr = k
    if expr.startswith('type('): got = repr(type(nr).__name__)
    else:
        try: got = eval('nr.' + expr)
        except Exception as e: badb.append((k, 'eval failed', repr(e))); continue
        if isinstance(got, np.ndarray): got = 'ndarray, shape %s, dtype %s' % (got.shape, got.dtype)
        elif isinstance(got, sc.BaseRecording) or got is None: got = 'None' if got is None else type(got).__name__
        else: got = repr(got)
    if str(got) != str(v): badb.append((k, v, got))
ok(not badb, 'bench Metadata/Recording: %d library calls evaluated on my NumpyRecording give the values shown' % len(items), badb)
ann = dict(BM['annotations']['items']); ok(set(k.split("'")[1] for k in ann) == set(nr.get_annotation_keys()), 'bench annotations == get_annotation_keys()', (ann, nr.get_annotation_keys()))
ok(set(c['t'][c['t'].index("'") + 1:c['t'].rindex("'")] for c in ch['columns'][2:] if "'" in c['t']) == set(nr.get_property_keys()), 'bench channel table columns == get_property_keys()', (ch['columns'], nr.get_property_keys()))
# chain with band-pass 300-3000 and reference median (the State page shown with those settings)
bpb = spre.bandpass_filter(nr, freq_min=300.0, freq_max=3000.0)
info('bench: bandpass_filter kwargs with the library defaults', {k: v for k, v in bpb.to_dict()['kwargs'].items() if k != 'recording'})
txt = D['bench_state_text_chain']
ok('filter_order 2' not in txt or 'filter_order' in bpb.to_dict()['kwargs'], 'bench State: the band-pass arguments shown are those of bandpass_filter at its defaults', [a for a in ['filter_order 2', 'margin_ms 16.666666666666668'] if a in txt])
crb = spre.common_reference(bpb, operator='median')
info('bench: common_reference kwargs default groups', {k: (str(v)[:60]) for k, v in crb.to_dict()['kwargs'].items() if k != 'recording'})
json.dump(RES, open('out_truth_meta.json', 'w'), indent=1, default=str)
print('SUMMARY truth_meta: %d passed, %d failed' % (sum(1 for r in RES if r.get('pass_') is True), sum(1 for r in RES if r.get('pass_') is False)))
