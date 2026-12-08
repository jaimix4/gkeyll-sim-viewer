#!/usr/bin/env python
"""Write viewer/colormaps.json: 256-entry RGB tables (poster inferno-diverging + standard diverging maps)."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

HERE = os.path.dirname(os.path.abspath(__file__))


def inferno_diverging():  # identical to poster_fig_blobs.inferno_diverging (poster Fig. 2 / Fig. 5)
    inf = plt.get_cmap("inferno")
    return LinearSegmentedColormap.from_list("inferno_div", [inf(0.12), inf(0.38), "#F6F1EA", inf(0.84), inf(0.62)])


maps = {"poster (inferno diverging)": inferno_diverging()}
for name in ("RdBu_r", "coolwarm", "seismic", "PuOr_r", "twilight_shifted", "gray"):
    maps[name] = plt.get_cmap(name)
out = {k: [[int(round(255 * c)) for c in m(i / 255)[:3]] for i in range(256)] for k, m in maps.items()}
with open(os.path.join(HERE, "viewer", "colormaps.json"), "w") as fh:
    json.dump(out, fh)
print("wrote", list(out))
