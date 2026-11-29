import numpy as np, warnings; warnings.simplefilter('ignore')
from probeinterface import Probe
from scipy.interpolate import RegularGridInterpolator
import spikeinterface.widgets as sw
P, pitch = 4, 60.0; rng = np.random.default_rng(1)
pos = np.array([[c * pitch, r * pitch] for r in range(P) for c in range(P)]); v = rng.uniform(0, 10, P * P)
pr = Probe(ndim=2); pr.set_contacts(positions=pos, shapes='square', shape_params={'width': 10})
img, xl, yl = pr.to_image(v, pixel_size=5.0, method='linear', xlims=(0, (P - 1) * pitch), ylims=(0, (P - 1) * pitch))
G = v.reshape(P, P); rgi = RegularGridInterpolator((np.arange(P) * pitch, np.arange(P) * pitch), G)
ny, nx = img.shape; ys = np.arange(yl[0], yl[1], 5.0)[:ny]; xs = np.arange(xl[0], xl[1], 5.0)[:nx]
YY, XX = np.meshgrid(ys, xs, indexing='ij'); B = rgi(np.stack([YY.ravel(), XX.ravel()], -1)).reshape(ny, nx)
d = np.abs(img - B); onl = (np.isclose(YY % pitch, 0) | np.isclose(XX % pitch, 0))
print('to_image vs bilinear: max diff inside cells %.3f, on grid lines %.2e' % (np.nanmax(d[~onl]), np.nanmax(d[onl])))
print('widgets mentioning rate/firing:', [n for n in dir(sw) if any(k in n.lower() for k in ('rate', 'firing', 'ifr'))])
