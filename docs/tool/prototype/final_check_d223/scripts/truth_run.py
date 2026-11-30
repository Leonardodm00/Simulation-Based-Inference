import warnings; warnings.filterwarnings('ignore')
import numpy as np, inspect, json
import spikeinterface.core as si, spikeinterface.preprocessing as spre, spikeinterface.widgets as sw
from spikeinterface.core import recording_tools as rt
R = {}
rec = si.NumpyRecording([np.random.default_rng(0).normal(size=(30000, 4)).astype('float32')], sampling_frequency=30000.)
R['numpy_annot'] = rec.get_annotation_keys(); R['numpy_isfilt'] = rec.is_filtered(); R['numpy_props'] = list(rec.get_property_keys())
R['numpy_scaleable'] = rec.has_scaleable_traces()
rec2 = rec.clone(); rec2.set_channel_gains(1.0); R['gain_only_scaleable'] = rec2.has_scaleable_traces(); rec2.set_channel_offsets(0.0); R['gain_offset_scaleable'] = rec2.has_scaleable_traces()
gen = si.generate_recording(num_channels=4, durations=[1.0]); R['gen_annot'] = gen.get_annotation_keys(); R['gen_props'] = list(gen.get_property_keys())
bp = spre.bandpass_filter(gen); R['bp_isfilt'] = bp.is_filtered(); cr = spre.common_reference(gen); R['cr_isfilt'] = cr.is_filtered(); cr2 = spre.common_reference(bp); R['bp_then_cr_isfilt'] = cr2.is_filtered()
R['get_parent_bp_is_gen'] = bp.get_parent() is gen; R['gen_parent'] = gen.get_parent()
d = cr2.to_dict(recursive=True); R['to_dict_keys'] = sorted(d.keys()); R['nested'] = 'recording' in d['kwargs'] and isinstance(d['kwargs']['recording'], dict)
R['props_in_to_dict'] = sorted(d['properties'].keys())
R['has_location_prop'] = 'location' in gen.get_property_keys()
R['numpy_json_serializable'] = rec.check_serializability('json')
sig = inspect.signature(spre.bandpass_filter); R['bandpass_sig'] = str(sig)
from spikeinterface.preprocessing.filter import BandpassFilterRecording, FilterRecording
R['BandpassFilterRecording_init'] = str(inspect.signature(BandpassFilterRecording.__init__)); R['FilterRecording_init'] = str(inspect.signature(FilterRecording.__init__))
from spikeinterface.preprocessing.common_reference import CommonReferenceRecording
R['CR_init'] = str(inspect.signature(CommonReferenceRecording.__init__))
R['plot_rasters'] = str(inspect.signature(sw.plot_rasters)) if hasattr(sw, 'plot_rasters') else None
R['plot_isi'] = str(inspect.signature(sw.plot_isi_distribution))
R['plot_traces'] = str(inspect.signature(sw.plot_traces))
R['get_noise_levels'] = str(inspect.signature(rt.get_noise_levels))
src = inspect.getsource(rt); R['mad_const'] = '0.6744897501960817' in src
from spikeinterface.core import time_series_tools as tst
try:
    R['grss'] = str(inspect.signature(tst.get_random_sample_slices))
except Exception as ex: R['grss'] = repr(ex)
from spikeinterface.preprocessing import pipeline as pp
R['pipeline_names'] = [n for n in ['PreprocessingPipeline', 'apply_preprocessing_pipeline', '_make_pipeline_list_from_recording_dict', 'get_preprocessing_list_from_file'] if hasattr(pp, n)]
import spikeinterface.core.binaryrecordingextractor as bre
R['binary_init'] = str(inspect.signature(bre.BinaryRecordingExtractor.__init__))
# probeinterface Probe attributes
import probeinterface as pi
pr = pi.generate_dummy_probe(); R['probe_attrs'] = {a: hasattr(pr, a) for a in ['manufacturer', 'model_name', 'serial_number', 'name', 'si_units', 'ndim', 'contact_shapes', 'contact_shape_params', 'probe_planar_contour', 'device_channel_indices', 'contact_ids', 'contact_annotations', 'annotations']}
R['probe_manuf_none'] = pi.Probe().manufacturer if hasattr(pi.Probe(), 'manufacturer') else 'n/a'
# gaussian_kde
from scipy import stats, ndimage
try: stats.gaussian_kde(np.array([2., 2., 2.])); R['kde_single'] = 'no error'
except Exception as ex: R['kde_single'] = type(ex).__name__
x = np.random.default_rng(1).normal(size=37); k = stats.gaussian_kde(x, bw_method=0.5 * 37 ** (-0.2)); R['kde_h_rel'] = float(abs(np.sqrt(k.covariance[0, 0]) - 0.5 * 37 ** (-0.2) * x.std(ddof=1)) / (x.std(ddof=1)))
R['gaussian_filter_sig'] = str(inspect.signature(ndimage.gaussian_filter))
import matplotlib.cbook as cb; v = np.random.default_rng(2).exponential(size=130); b = cb.boxplot_stats(v, whis=1.5)[0]; q1, q3 = np.quantile(v, [.25, .75]); iqr = q3 - q1
R['boxplot_eq'] = bool(np.isclose(b['q1'], q1) and np.isclose(b['whislo'], v[v >= q1 - 1.5 * iqr].min()) and np.isclose(b['whishi'], v[v <= q3 + 1.5 * iqr].max()))
from scipy import interpolate
R['variation_ddof0'] = bool(np.isclose(stats.variation(x), x.std() / x.mean()))
json.dump(R, open('/home/claude/work/proto/final_check_d223/out/truth_run.json', 'w'), indent=1, default=str)
for k, v in R.items(): print(k, '=', v)
