"""Animated logo, round 3 (2026-11-28): the clean version, reshaped.

Sequence (the user, 18:17): the probe -> its raster -> encoder and flow together -> the posterior, a mesh whose
point density is the density -> a last picture that says what the result is for.  Two candidate endings:
  net : the network the posterior describes (nodes and their connections, the inferred ones in rose);
  est : the answer read off the posterior, one density per parameter with its credible interval in rose.
The posterior itself is a lattice of points pushed through its map, so that the local density of points is the
density (round 2 drew 512 random samples).
No words under the name.  Same 512 points, sizes, colours and look as rounds 1-2.

What makes the motion smoother than round 2:
  1. matching: point i's slot in each picture is chosen by optimal assignment (squared distance) to its slots in
     the pictures before and after, round the whole loop (scipy.optimize.linear_sum_assignment, block-coordinate
     descent, picture 0 fixed).  Points travel short distances, so a picture deforms into the next instead of
     dissolving into a cloud;
  2. easing: minimum-jerk profile 10u^3 - 15u^4 + 6u^5 (zero speed and zero acceleration at both ends);
  3. swirl: during a move each point is carried by a smooth divergence-free field (sum of three plane waves of a
     stream function), weighted by sin(pi e) so it vanishes at both ends; neighbours swirl together;
  4. timing: a picture every 3.0 s (round 2: 3.4 s), every picture complete and still (but for a 0.4-unit drift)
     for 0.6 s; in the other 2.4 s a point moves for 1.5 to 2.4 s, longer the longer its path, and the points with
     short paths leave in a left-to-right sweep, so no point is fast;
  5. motion blur and drift as in round 2.

Usage: python3 logo_video3.py check              assertions, no drawing
       python3 logo_video3.py frames net|est     contact sheet in /tmp/logo_out3
       python3 logo_video3.py still net|est t..  full-size frames
       python3 logo_video3.py video net|est      /tmp/logo_out3/sbitool_logo_<ending>.mp4
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import linear_sum_assignment
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial import Delaunay
from scipy.stats import norm

W = H = 900
SS = 2
FPS = 30
SEG, HOLD, DMIN, JIT = 3.0, 0.6, 1.5, 0.3
SWIRL, DRIFT, SHUT = 3.0, 0.4, 0.5
GROUND, INK, ACCENT = (0, 0, 0), (244, 236, 236), (233, 188, 185)
TINT = (238, 158, 168)                  # rose for what the last picture highlights
CLOUD, OX, OY = 620.0, 140.0, 50.0
INTER = "/usr/share/fonts/opentype/inter/"
OUT = "/tmp/logo_out3"

_d = json.load(open("/tmp/logo_shapes.json"))
OLD = np.array(_d["shapes"], dtype=float)                          # round 1-2 pictures, (6, N, 2), 0..100
N = OLD.shape[1]
RAD = np.array([p["r"] for p in _d["pts"]], dtype=float) * 3.2 * CLOUD / 520.0 / 2.0
ACC = np.array([p["acc"] for p in _d["pts"]], dtype=bool)
OPA = np.array([float(p["o"]) for p in _d["pts"]])
J = np.array([p["d"] for p in _d["pts"]], dtype=float) / 650.0     # 0..1, jitter source


def alloc(total, weights):
    """Integer counts proportional to weights summing to total (largest remainder)."""
    q = total * np.asarray(weights, float) / np.sum(weights)
    c = np.floor(q).astype(int)
    c[np.argsort(q - c)[::-1][: total - c.sum()]] += 1
    return c


def centre(p):
    """Shift so the bounding box is centred on (50, 50)."""
    return p + (50.0 - 0.5 * (p.min(0) + p.max(0)))


def hourglass():
    """Encoder and flow together: the encoder's stages narrow to the embedding, the flow's sheet widens from it."""
    hts = [84, 84, 64, 64, 64, 48, 48, 48, 34, 34, 34, 22, 22, 12]
    pts = []
    for j, (h, c) in enumerate(zip(hts, alloc(232, hts))):
        pts += [[6 + 2.9 * j, 50 - h / 2 + h * (k + 0.5) / c] for k in range(c)]
    C, R = 20, 14                                                   # 280 points
    for c in range(C):
        u = c / (C - 1)
        s = u * u * (3 - 2 * u)
        h = 8 + 74 * s
        for r in range(R):
            v = r / (R - 1)
            vv = v + 0.10 * s * np.sin(2 * np.pi * v)
            pts.append([49 + 45 * u, 50 + (vv - 0.5) * h - 9 * u * np.sin(1.4 * np.pi * u)])
    return centre(np.array(pts)), np.zeros(N)


def posterior():
    """512 points of a Fibonacci lattice on the unit square, u = ((i + 0.5) / N, frac(i phi)), truncated to
    [0.02, 0.98]^2 and pushed through the curved posterior's map theta1 = 50 + 15 a, theta2 = 64 - 9.5 a^2 + 6 b,
    a = Phi^-1(u1), b = Phi^-1(u2): evenly spread in u, so the local density of points is the (truncated) posterior
    density, with no grid lines."""
    i = np.arange(N)
    u = 0.02 + 0.96 * np.stack([(i + 0.5) / N, np.mod(i * (np.sqrt(5) - 1) / 2, 1.0)], 1)
    a, b = norm.ppf(u[:, 0]), norm.ppf(u[:, 1])
    p = np.stack([50 + 15 * a, 64 - 9.5 * a * a + 6 * b], 1)
    return centre(p), np.zeros(N)


def network():
    """The network the parameters describe: 11 neurons (discs, the hub largest), connections as dotted lines
    (minimum spanning tree of the Delaunay graph plus the 6 shortest other edges); the hub's connections in rose."""
    rng = np.random.default_rng(11)
    lat = [[18 + 22 * c + (11 if r % 2 else 0), 20 + 20 * r] for r in range(4) for c in range(4 - r % 2)]   # 4,3,4,3
    nodes = np.array(lat, float)[[0, 1, 2, 3, 4, 5, 6, 8, 9, 11, 12]] + rng.uniform(-4.5, 4.5, (11, 2))
    K = len(nodes)
    Dm = np.hypot(*(nodes[:, None] - nodes[None]).transpose(2, 0, 1))
    tri = set()
    for s in Delaunay(nodes).simplices:
        for a, b in ((0, 1), (1, 2), (0, 2)):
            tri.add(tuple(sorted((int(s[a]), int(s[b])))))
    G = np.zeros((K, K))
    for a, b in tri:
        G[a, b] = Dm[a, b]
    mst = minimum_spanning_tree(G).toarray()
    edges = [tuple(sorted((int(a), int(b)))) for a, b in zip(*np.nonzero(mst))]
    edges += sorted([e for e in tri if e not in edges], key=lambda e: Dm[e])[:6]
    deg = np.bincount(np.array(edges).ravel(), minlength=K)
    hub = int(deg.argmax())
    n_node = 10 + 3 * deg
    pts, tint = [], []
    gold = np.pi * (3 - np.sqrt(5))
    rim = []
    for k in range(K):
        R = 0.78 * np.sqrt(n_node[k])
        rim.append(R + 1.6)
        for i in range(n_node[k]):
            r = R * np.sqrt((i + 0.5) / n_node[k])
            pts.append([nodes[k, 0] + r * np.cos(i * gold), nodes[k, 1] + r * np.sin(i * gold)])
            tint.append(0.0)
    L = np.array([Dm[e] - rim[e[0]] - rim[e[1]] for e in edges])
    for (a, b), c, ln in zip(edges, alloc(N - len(pts), L), L):
        d = (nodes[b] - nodes[a]) / Dm[a, b]
        for i in range(c):
            pts.append(nodes[a] + d * (rim[a] + ln * (i + 0.5) / c))
            tint.append(0.8 if hub in (a, b) else 0.0)
    return centre(np.array(pts)), np.array(tint)


def estimates():
    """The answer: one density per parameter (axis, outline, and a fill whose columns sit at the quantiles, so it is
    densest at the estimate); the fill inside the central 90 % interval in rose."""
    rows = [(27.0, 38.0, 4.5), (50.0, 61.0, 7.0), (73.0, 45.0, 5.5)]  # baseline y, centre, standard deviation
    Amp = 15.0
    pts, tint = [], []
    for ri, (yb, c, s) in enumerate(rows):
        nb = 44 + (2 if ri == 0 else 0)
        pts += [[12 + 76 * (i + 0.5) / nb, yb] for i in range(nb)]
        tint += [0.0] * nb
        xs = np.linspace(c - 3.2 * s, c + 3.2 * s, 4000)
        ys = yb - 1.5 - Amp * np.exp(-0.5 * ((xs - c) / s) ** 2)
        arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))])
        at = np.interp((np.arange(56) + 0.5) / 56 * arc[-1], arc, np.arange(len(xs)))
        pts += [[np.interp(t, np.arange(len(xs)), xs), np.interp(t, np.arange(len(xs)), ys)] for t in at]
        tint += [0.0] * 56
        for qi in range(14):
            z = norm.ppf((qi + 0.5) / 14)
            x = c + s * z
            top = Amp * np.exp(-0.5 * z * z)
            for lv in range(5):
                pts.append([x, yb - 1.5 - top * (lv + 0.5) / 5.5])
                tint.append(0.75 if abs(z) < norm.ppf(0.95) else 0.0)
    return centre(np.array(pts)), np.array(tint)


ENDINGS = {"net": network, "est": estimates}


def pictures(ending):
    """The five pictures as slot sets (N, 2) with a rose weight per slot, before matching."""
    z = np.zeros(N)
    return [(centre(OLD[0]), z), (centre(OLD[1]), z), hourglass(), posterior(), ENDINGS[ending]()]


def match(pics, sweeps=8):
    """Assign slots to points round the loop: picture 0 keeps its order; each other picture k gets the assignment
    that minimises sum_i |s - p_{k-1}(i)|^2 + |s - p_{k+1}(i)|^2 given its neighbours (exact linear assignment),
    swept until the loop's total cost stops falling.  Returns per-picture positions and weights indexed by point."""
    K = len(pics)
    P = [pics[0][0]] + [None] * (K - 1)
    T = [pics[0][1]] + [None] * (K - 1)
    for k in range(1, K):                                           # greedy chain to start
        S, w = pics[k]
        cost = ((P[k - 1][:, None] - S[None]) ** 2).sum(-1)
        _, col = linear_sum_assignment(cost)
        P[k], T[k] = S[col], w[col]

    def total():
        return sum(((P[(k + 1) % K] - P[k]) ** 2).sum() for k in range(K))

    hist = [total()]
    for _ in range(sweeps):
        for k in range(1, K):
            S, w = pics[k]
            cost = ((P[k - 1][:, None] - S[None]) ** 2).sum(-1) + ((P[(k + 1) % K][:, None] - S[None]) ** 2).sum(-1)
            _, col = linear_sum_assignment(cost)
            P[k], T[k] = S[col], w[col]
        hist.append(total())
        if hist[-2] - hist[-1] < 1e-6 * hist[-2]:
            break
    return np.array(P), np.array(T), hist


def minjerk(u):
    u = np.clip(u, 0.0, 1.0)
    return u ** 3 * (10 - 15 * u + 6 * u * u)


class Motion:
    def __init__(self, ending):
        self.P, self.T, self.hist = match(pictures(ending))
        self.K = len(self.P)
        self.TOTAL = self.K * SEG
        rng = np.random.default_rng(20261130)
        self.nx, self.ny = rng.integers(3, 8, N), rng.integers(3, 8, N)
        self.px, self.py = rng.uniform(0, 2 * np.pi, N), rng.uniform(0, 2 * np.pi, N)
        self.dly, self.dur, self.waves = [], [], []
        for k in range(self.K):
            a, b = self.P[k], self.P[(k + 1) % self.K]
            xm = 0.5 * (a[:, 0] + b[:, 0])
            g = (xm - xm.min()) / (xm.max() - xm.min())
            L = np.hypot(*(b - a).T)
            f = np.minimum(1.0, L / L.max())
            dur = DMIN + (SEG - HOLD - DMIN) * f                    # longer paths take longer ...
            self.dur.append(dur)
            self.dly.append((SEG - HOLD - dur) * ((1 - JIT) * g + JIT * J))   # ... and start earlier; the rest sweep
            ang = rng.uniform(0, 2 * np.pi, 3)
            kk = 2 * np.pi / rng.uniform(35, 60, 3)
            self.waves.append((np.stack([kk * np.cos(ang), kk * np.sin(ang)], 1), rng.uniform(0, 2 * np.pi, 3)))

    def field(self, k, p):
        """Divergence-free unit-scale field: psi = sum sin(k.x + phi) / |k|, F = (d psi/dy, -d psi/dx), halved."""
        kv, ph = self.waves[k]
        c = np.cos(p @ kv.T + ph)                                   # (N, 3)
        kn = np.hypot(kv[:, 0], kv[:, 1])
        return 0.5 * np.stack([(c * kv[:, 1] / kn).sum(1), -(c * kv[:, 0] / kn).sum(1)], 1)

    def at(self, t):
        """Positions (N, 2) in 0..100 units and rose weights (N,) at time t (0 <= t <= TOTAL)."""
        k = int(np.clip(np.floor(t / SEG), 0, self.K - 1))
        tau = t - k * SEG
        a, b = self.P[k], self.P[(k + 1) % self.K]
        e = minjerk((tau - HOLD - self.dly[k]) / self.dur[k])
        lin = a + (b - a) * e[:, None]
        L = np.hypot(*(b - a).T)
        amp = SWIRL * (0.35 + 0.65 * np.minimum(1.0, L / 20.0)) * np.sin(np.pi * e)
        pos = lin + amp[:, None] * self.field(k, lin)
        w = 2 * np.pi * t / self.TOTAL
        pos = pos + DRIFT * np.stack([np.cos(self.nx * w + self.px), np.sin(self.ny * w + self.py)], 1)
        tint = self.T[k] + (self.T[(k + 1) % self.K] - self.T[k]) * e
        return pos, tint

    def lit(self, t):
        k = int(np.clip(np.floor(t / SEG), 0, self.K - 1))
        return k if t - k * SEG < HOLD + (SEG - HOLD) / 2 else (k + 1) % self.K


F_WORD = ImageFont.truetype(INTER + "Inter-SemiBold.otf", 46 * SS)


def frame(M, t):
    dt = SHUT / (2 * FPS)
    p0, _ = M.at(max(0.0, t - dt))
    p1, _ = M.at(min(M.TOTAL, t + dt))
    _, tint = M.at(t)
    q0 = p0 * CLOUD / 100.0 + np.array([OX, OY])
    q1 = p1 * CLOUD / 100.0 + np.array([OX, OY])
    ln = np.hypot(*(q1 - q0).T)
    o = OPA * (1 + 2 * ln / (np.pi * RAD)) ** -0.6
    base = np.where(ACC[:, None], np.array(ACCENT), np.array(INK)).astype(float)
    base = base * (1 - tint[:, None]) + np.array(TINT, float) * tint[:, None]
    o = np.maximum(o, tint * 0.85)                                  # rose points read at full strength
    col = (base * o[:, None]).astype(int)
    im = Image.new("RGB", (W * SS, H * SS), GROUND)
    dr = ImageDraw.Draw(im)
    for i in np.argsort(col.sum(1)):
        r = RAD[i] * SS
        x0, y0 = q0[i] * SS
        x1, y1 = q1[i] * SS
        c = tuple(int(v) for v in col[i])
        if ln[i] * SS > 0.6:
            dr.line([(x0, y0), (x1, y1)], fill=c, width=max(1, int(round(2 * r))))
            dr.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=c)
        dr.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=c)
    dr.text((W * SS / 2, 752 * SS), "sbitool", font=F_WORD, fill=INK, anchor="mm")
    lit, K = M.lit(t), M.K
    x = W / 2 - (8 * (K - 1) + 22 + 8 * (K - 1)) / 2
    for i in range(K):                                              # the small marks, one per picture
        w = 22 if i == lit else 8
        dr.rounded_rectangle([x * SS, 806 * SS, (x + w) * SS, 814 * SS], radius=4 * SS,
                             fill=ACCENT if i == lit else tuple(int(c * 0.3) for c in ACCENT))
        x += w + 8
    return im.resize((W, H), Image.LANCZOS)


def check():
    ok = True

    def need(cond, msg):
        nonlocal ok
        print(("PASS  " if cond else "FAIL  ") + msg)
        ok &= bool(cond)

    for ending in ENDINGS:
        pics = pictures(ending)
        need(all(p.shape == (N, 2) and w.shape == (N,) for p, w in pics), "%s: five pictures of %d slots" % (ending, N))
        need(all(np.isfinite(p).all() and p.min() >= 0 and p.max() <= 100 for p, _ in pics),
             "%s: every slot inside the 0..100 box" % ending)
        M = Motion(ending)
        # matching: each picture is a permutation of its slots; picture 0 untouched
        perm_ok = all(np.allclose(np.sort(M.P[k], axis=0), np.sort(pics[k][0], axis=0)) and
                      np.isclose(M.T[k].sum(), pics[k][1].sum()) for k in range(M.K))
        need(perm_ok and np.array_equal(M.P[0], pics[0][0]), "%s: matched pictures are permutations of their slots" % ending)
        naive = sum(np.hypot(*(pics[(k + 1) % 5][0] - pics[k][0]).T).mean() for k in range(5)) / 5
        ot = sum(np.hypot(*(M.P[(k + 1) % 5] - M.P[k]).T).mean() for k in range(5)) / 5
        print("      %s: mean path %.1f units matched vs %.1f in construction order; loop cost by sweep %s"
              % (ending, ot, naive, [int(h) for h in M.hist]))
        need(ot < naive and all(M.hist[i + 1] <= M.hist[i] + 1e-6 for i in range(len(M.hist) - 1)),
             "%s: matching shortens the paths and its cost never rises" % ending)
        need(all((HOLD + d + u).max() <= SEG + 1e-9 and d.min() >= 0 for d, u in zip(M.dly, M.dur)),
             "%s: every point lands within its 3.0 s" % ending)
        pa, ta = M.at(0.0)
        pb, tb = M.at(M.TOTAL)
        need(np.abs(pa - pb).max() < 1e-9 and np.abs(ta - tb).max() < 1e-12, "%s: last frame = first frame" % ending)
        for k in range(M.K):                                        # each picture complete during [k SEG, k SEG + HOLD]
            ts = np.linspace(k * SEG, k * SEG + HOLD, 5)
            dev = max(np.abs(M.at(t)[0] - M.P[k]).max() for t in ts)
            need(dev <= DRIFT * np.sqrt(2) + 1e-9, "%s: picture %d complete for %.1f s (max offset %.2f = drift only)"
                 % (ending, k, HOLD, dev))
        ts = np.arange(0, M.TOTAL + 1e-9, 1.0 / FPS)
        pos = np.array([M.at(t)[0] for t in ts]) * CLOUD / 100.0
        step = np.hypot(*(pos[1:] - pos[:-1]).transpose(2, 0, 1))
        acc = np.hypot(*(pos[2:] - 2 * pos[1:-1] + pos[:-2]).transpose(2, 0, 1))
        print("      %s: peak step %.1f px/frame (round 2: 11.1), peak change of step %.2f (round 2: 0.53), "
              "mean step while moving %.2f (round 2: 2.61)" % (ending, step.max(), acc.max(), step[step > 0.3].mean()))
        need(step.max() < 11.1 and acc.max() < 0.53, "%s: peak speed and peak acceleration below round 2's" % ending)
    print("ALL PASS" if ok else "SOME FAILED")
    return ok


if __name__ == "__main__":
    mode = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    if mode == "check":
        sys.exit(0 if check() else 1)
    M = Motion(sys.argv[2])
    if mode == "still":
        for t in sys.argv[3:]:
            frame(M, float(t)).save("%s/still_%s_%s.png" % (OUT, sys.argv[2], t))
    elif mode == "frames":
        ts = [0.3, 1.6, 2.2, 3.3, 4.6, 5.2, 6.3, 7.6, 8.2, 9.3, 10.6, 11.2, 12.3, 13.6, 14.2, 14.9]
        sheet = Image.new("RGB", (4 * 450, 4 * 450))
        for i, t in enumerate(ts):
            sheet.paste(frame(M, t).resize((450, 450), Image.LANCZOS), ((i % 4) * 450, (i // 4) * 450))
        sheet.save("%s/test_frames_%s.png" % (OUT, sys.argv[2]))
        print("frames at", ts)
    else:
        out, tmp = "%s/sbitool_logo_%s.mp4" % (OUT, sys.argv[2]), "%s/part_sbitool_logo_%s.mp4" % (OUT, sys.argv[2])
        n = int(round(M.TOTAL * FPS))
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                               "-framerate", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                               "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
        for i in range(n):
            ff.stdin.write(frame(M, i / FPS).tobytes())
        ff.stdin.close()
        if ff.wait() != 0:
            sys.exit("ffmpeg failed")
        os.replace(tmp, out)
        print("written", out, n, "frames", M.TOTAL, "s")
