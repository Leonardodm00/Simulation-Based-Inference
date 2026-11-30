import json, base64, math, numpy as np
import spikeinterface.core as si
D = json.load(open('out/an/data.json'))
out = {}
for r in D['recordings'][:2]:
    R = r['recording']; env = r['env']; name = R['name']
    rec = si.load('/home/claude/work/proto/analysis/data/%s_preprocessed' % name)
    out[name] = dict(cls=type(rec).__name__, nch=rec.get_num_channels(), fs=rec.get_sampling_frequency(), n=rec.get_num_samples(), chans=list(map(str, rec.get_channel_ids()[:3])))
    ne = len(R['ids']); C = env['cols']; n = R['n_samples']
    q = np.frombuffer(base64.b64decode(env['b64']), dtype='<i2').reshape(ne, C, 2).astype(float) * np.asarray(env['scale'])[:, None, None]
    tr = rec.get_traces(return_in_uV=True if rec.has_scaleable_traces() else False).astype(np.float64)  # (n, ch)
    bnd = [int(math.floor(j * n / C)) for j in range(C + 1)]
    mn = np.stack([tr[bnd[k]:bnd[k + 1]].min(0) for k in range(C)], 1); mx = np.stack([tr[bnd[k]:bnd[k + 1]].max(0) for k in range(C)], 1)
    sc = np.asarray(env['scale'])[:, None]
    out[name]['env_min_maxabs_over_scale'] = float(np.max(np.abs(mn - q[:, :, 0]) / sc)); out[name]['env_max_maxabs_over_scale'] = float(np.max(np.abs(mx - q[:, :, 1]) / sc))
    W = env.get('win')
    if W:
        wq = np.frombuffer(base64.b64decode(W['b64']), dtype='<i2').reshape(ne, W['L']).astype(float) * np.asarray(W['scale'])[:, None]
        out[name]['win_maxabs_over_scale'] = float(np.max(np.abs(tr[W['k0']:W['k0'] + W['L']].T - wq) / np.asarray(W['scale'])[:, None]))
    # noise: the property noise_level_mad_raw if present, and SI's get_noise_levels
    keys = rec.get_property_keys(); out[name]['props'] = list(keys)
    if 'noise_level_mad_raw' in keys:
        nl = np.asarray(rec.get_property('noise_level_mad_raw'), float); out[name]['noise_vs_property_maxrel'] = float(np.max(np.abs(nl - np.asarray(env['noise'])) / nl))
    # spike trains: detect peaks with the stated detection on this recording
    from spikeinterface.sortingcomponents.peak_detection import detect_peaks
    det = D['detection']
    try:
        nl2 = si.get_noise_levels(rec, return_in_uV=False, method='mad')
    except TypeError:
        nl2 = si.get_noise_levels(rec, return_scaled=False, method='mad')
    out[name]['noise_vs_get_noise_levels_maxrel'] = float(np.max(np.abs(nl2 - np.asarray(env['noise'])) / nl2))
    pk = detect_peaks(rec, method='by_channel', method_kwargs=dict(peak_sign=det['peak_sign'], detect_threshold=det['detect_threshold'], exclude_sweep_ms=det['exclude_sweep_ms'], noise_levels=np.asarray(env['noise'])), job_kwargs=dict(n_jobs=1, progress_bar=False))
    same = 0; diff = 0
    for ci, e in enumerate(R['ids']):
        mine = np.sort(pk['sample_index'][pk['channel_index'] == ci]); theirs = np.asarray(R['spikes'][ci])
        if len(mine) == len(theirs) and np.array_equal(mine, theirs): same += 1
        else: diff += 1
    out[name]['detect_peaks_equal_trains'] = (same, diff, int(len(pk)), int(sum(len(s) for s in R['spikes'])))
print(json.dumps(out, indent=1))
