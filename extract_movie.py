#!/usr/bin/env python
"""Extract fluctuation movies of a 3x2v Gkeyll run for the browser viewer (viewer/index.html).

Same quantities and views as poster Fig. 2 (poster_fig_blobs.py / fluct_snapshot.py):
  * left : poloidal (R, Z) cut at a fixed toroidal angle (Antoine's gk-rz, follows field lines)
  * right: (x, y) plane at the outboard midplane z = 0
  * value: dn/<n>_y for densities, dphi [V] for the potential (fluctuation about the binormal mean)

Output in movie/data/<run>/ :
  meta.json                     shapes, times, axes, LCFS / boundary curves, quantities, scales
  <q>_rz.i16, <q>_xy.i16        int16 per frame (value = int16 * scale; -32768 = no data)
  rz_index.i32                  pixel -> cell map of the poloidal panel (cell = i*nz + j, -1 = outside)

Usage (env pgkyl-av, from this folder):
  python extract_movie.py ../../3d_sim_101                          # all frames, ion_M0, elc_M0, field
  python extract_movie.py ../../3d_sim_101 --frames 432:863 --quantities ion_M0 --jobs 6
Then:  ./view.sh            (opens the viewer in the browser)
"""
import argparse, json, os, sys, time
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")          # one thread per worker process (set before numpy import)
from multiprocessing import Pool
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))       # tcv-sims/analysis: gk3d.py, fluct_snapshot.py

LABELS = {"ion_M0": ("δn_i / ⟨n_i⟩_y", "Ion density"),
          "elc_M0": ("δn_e / ⟨n_e⟩_y", "Electron density"),
          "field":  ("δφ [V]", "Potential")}
NODATA = -32768


def rel(full, fl, q):
    if q == "field":
        return fl
    with np.errstate(divide="ignore", invalid="ignore"):
        return fl / (full - fl)


_G = {}


def _init(sim_dir):
    import gk3d
    _G["path"], _G["name"] = gk3d.link_geometry(sim_dir, verbose=False)


def _one(args):
    """One (quantity, frame): returns rz values (nx, nz), xy values (nx, ny), time [s]."""
    q, frame, phi_tor, nz_interp = args
    import fluct_snapshot as fs
    path, name = _G["path"], _G["name"]
    R, Z, full, fl, _ = fs.rz_map(path, name, q, frame, phi_tor, nz_interp)
    xe, ye, a, afl, z0, t = fs.xy_map(path, name, q, frame)
    return rel(full, fl, q).astype(np.float32), rel(a, afl, q).astype(np.float32), float(t or np.nan)


def rz_index_map(R, Z, height_px):
    """Rasterise the curvilinear (R, Z) mesh: each pixel gets the id of the cell containing its centre."""
    from matplotlib.path import Path
    r0, r1, z0, z1 = R.min(), R.max(), Z.min(), Z.max()
    pad = 0.01 * (z1 - z0)
    r0, r1, z0, z1 = r0 - pad, r1 + pad, z0 - pad, z1 + pad
    H = int(height_px)
    W = int(round(H * (r1 - r0) / (z1 - z0)))
    dpx = (z1 - z0) / H                                # metres per pixel (square pixels)
    idx = np.full((H, W), -1, dtype=np.int32)
    nx, nz = R.shape[0] - 1, R.shape[1] - 1
    for i in range(nx):
        for j in range(nz):
            cr = np.array([R[i, j], R[i + 1, j], R[i + 1, j + 1], R[i, j + 1]])
            cz = np.array([Z[i, j], Z[i + 1, j], Z[i + 1, j + 1], Z[i, j + 1]])
            c0, c1 = int(np.floor((cr.min() - r0) / dpx)), int(np.ceil((cr.max() - r0) / dpx))
            w0, w1 = int(np.floor((z1 - cz.max()) / dpx)), int(np.ceil((z1 - cz.min()) / dpx))
            c0, c1, w0, w1 = max(c0, 0), min(c1, W), max(w0, 0), min(w1, H)
            if c1 <= c0 or w1 <= w0:
                continue
            cc, rr = np.meshgrid(np.arange(c0, c1), np.arange(w0, w1))
            pts = np.column_stack([r0 + (cc.ravel() + 0.5) * dpx, z1 - (rr.ravel() + 0.5) * dpx])
            inside = Path(np.column_stack([cr, cz])).contains_points(pts)
            idx[rr.ravel()[inside], cc.ravel()[inside]] = i * nz + j
    return idx, dict(r0=r0, r1=r1, z0=z0, z1=z1, W=W, H=H)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sim_dir")
    ap.add_argument("--quantities", default="ion_M0,elc_M0,field")
    ap.add_argument("--frames", default=None, help="inclusive range a:b (default: all)")
    ap.add_argument("--stride", type=int, default=1)
    ap.add_argument("--phi-tor", type=float, default=0.0, help="toroidal angle of the poloidal cut [deg]")
    ap.add_argument("--nz-interp", type=int, default=8, help="gk-rz refinement per z cell (as Fig. 2)")
    ap.add_argument("--rz-height", type=int, default=640, help="pixel height of the poloidal panel")
    ap.add_argument("--clip", type=float, default=2.0, help="|dn/<n>| clip before int16 quantisation")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--out", default=None, help="default: movie/data/<run>")
    a = ap.parse_args()

    import gk3d
    path, name = gk3d.link_geometry(a.sim_dir, verbose=False)
    _, _, allf = gk3d.find_run(path)
    lo, hi = (allf[0], allf[-1]) if a.frames is None else (int(v) for v in a.frames.split(":"))
    frames = [f for f in allf if lo <= f <= hi][:: a.stride]
    ctx = gk3d.read_ctx(path)
    geo = ctx.get("geometry", {})
    x_lcfs, Lx = geo.get("x_LCFS", 0.04), ctx.get("grid", {}).get("Lx", 0.12)
    out = a.out or os.path.join(HERE, "data", name)
    os.makedirs(out, exist_ok=True)
    print(f"[movie] {name}: {len(frames)} frames ({frames[0]}..{frames[-1]}, stride {a.stride}) -> {out}")

    # geometry (once): mesh, pixel map, axes
    import fluct_snapshot as fs
    R, Z, _, _, _ = fs.rz_map(path, name, "ion_M0", frames[0], a.phi_tor, a.nz_interp)
    xe, ye, _, _, z0, _ = fs.xy_map(path, name, "ion_M0", frames[0])
    t0 = time.time()
    idx, ext = rz_index_map(R, Z, a.rz_height)
    idx.tofile(os.path.join(out, "rz_index.i32"))
    print(f"[movie] poloidal pixel map {ext['W']}x{ext['H']} ({time.time() - t0:.1f} s)")
    nx, nz = R.shape[0] - 1, R.shape[1] - 1
    il = int(round(x_lcfs / Lx * nx))

    meta = dict(run=name, frames=frames, phi_tor=a.phi_tor, z_omp=float(z0),
                delta=geo.get("delta"), kappa=geo.get("kappa"),
                rz=dict(nx=nx, nz=nz, **ext,
                        lcfs=[R[il].round(5).tolist(), Z[il].round(5).tolist()],
                        inner=[R[0].round(5).tolist(), Z[0].round(5).tolist()],
                        outer=[R[nx].round(5).tolist(), Z[nx].round(5).tolist()]),
                xy=dict(nx=len(xe) - 1, ny=len(ye) - 1,
                        x_cm=((xe - x_lcfs) * 100).round(4).tolist(), y_cm=(ye * 100).round(4).tolist()),
                quantities={}, times_ms=None)

    jobs = [(q, f, a.phi_tor, a.nz_interp) for q in a.quantities.split(",") for f in frames]
    t0 = time.time()
    res = {}
    with Pool(a.jobs, initializer=_init, initargs=(a.sim_dir,)) as pool:
        for k, (job, r) in enumerate(zip(jobs, pool.imap(_one, jobs, chunksize=4))):
            res[job[:2]] = r
            if (k + 1) % 100 == 0 or k + 1 == len(jobs):
                el = time.time() - t0
                print(f"[movie] {k + 1}/{len(jobs)} ({el:.0f} s, ~{el / (k + 1) * (len(jobs) - k - 1):.0f} s left)",
                      flush=True)

    t_ms = np.array([res[(jobs[0][0], f)][2] * 1e3 for f in frames])
    ok = np.isfinite(t_ms)                       # some frames (e.g. 0) carry no time: fill linearly in frame number
    if not ok.all():
        fr = np.array(frames, float)
        t_ms = np.where(ok, t_ms, np.polyval(np.polyfit(fr[ok], t_ms[ok], 1), fr)) if ok.sum() > 1 else fr * 0.002
    meta["times_ms"] = [round(float(t), 5) for t in t_ms]
    for q in a.quantities.split(","):
        rz = np.stack([res[(q, f)][0] for f in frames])
        xy = np.stack([res[(q, f)][1] for f in frames])
        good = np.concatenate([rz[np.isfinite(rz)], xy[np.isfinite(xy)]])
        clip = a.clip if q != "field" else float(np.percentile(np.abs(good), 99.99))
        scale = clip / 32000.0
        for arr, tag in ((rz, "rz"), (xy, "xy")):
            v = np.clip(arr, -clip, clip) / scale
            v = np.where(np.isfinite(arr), np.round(v), NODATA).astype("<i2")
            v.tofile(os.path.join(out, f"{q}_{tag}.i16"))
        rms = float(np.sqrt(np.mean(good ** 2)))
        p995 = float(np.percentile(np.abs(good), 99.5))
        label, title = LABELS.get(q, (q, q))
        meta["quantities"][q] = dict(scale=scale, label=label, title=title, rms=rms, p995=p995,
                                     vmax_default=0.5 if q != "field" else round(p995, 1))
        print(f"[movie] {q}: rms {rms:.3g}, p99.5 {p995:.3g}, clip {clip:.3g}")
    with open(os.path.join(out, "meta.json"), "w") as fh:
        json.dump(meta, fh)
    root = os.path.dirname(os.path.abspath(out))           # index of all extracted runs, for the viewer
    runs = sorted(d for d in os.listdir(root) if os.path.exists(os.path.join(root, d, "meta.json")))
    with open(os.path.join(root, "runs.json"), "w") as fh:
        json.dump(runs, fh)
    print(f"[movie] done in {time.time() - t0:.0f} s -> {out}")


if __name__ == "__main__":
    main()
