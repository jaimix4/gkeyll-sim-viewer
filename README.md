# Gkeyll turbulence viewer: TCV run 00101

**Live viewer: [jaimecaballero.com/gkeyll-sim-viewer](https://jaimecaballero.com/gkeyll-sim-viewer/)**

A browser viewer that plays a 3D gyrokinetic simulation of edge turbulence in the TCV tokamak as a movie:
- **left:** a poloidal cross-section of the plasma at one toroidal angle;
- **right:** the outboard midplane, radial (x) × binormal (y);
- **value:** the fluctuation of the ion or electron density, δn/⟨n⟩_y, or of the electrostatic potential, δφ [V], about its binormal average.

Made by Jaime Caballero (DIFFER). The implementation was written with the help of an AI assistant (Claude). **The simulation is not ours:** it was run by Antoine Hoffmann and co-authors (see below). This viewer only displays fields derived from their published data.

## The simulation and where it comes from

**Run 00101** of the TCV Miller-shape scan: 256 full-f gyrokinetic simulations of the TCV boundary, run with Gkeyll.
- **Shape and power:** a limited, negative-triangularity plasma (elongation κ = 1.4, triangularity δ = −0.45), with 0.5 MW of core heating per species.
- **Model:** 3D2V full-f, electrostatic; deuterium ions and electrons.
- **Frames:** 864, 2 µs apart (0 – 1.73 ms).

**Paper (please cite):** A. C. D. Hoffmann, T. N. Bernard, M. Francisquez, G. W. Hammett, A. Hakim, *High-throughput full-f gyrokinetics of the tokamak boundary*, [arXiv:2605.01117](https://doi.org/10.48550/arXiv.2605.01117) (2026).

**Dataset (please cite):** [doi:10.5281/zenodo.20146930](https://doi.org/10.5281/zenodo.20146930). The files themselves are on the [NERSC archive portal](https://portal.nersc.gov/archive/home/a/ah1032/www/gkeyll_tcv_miller_scan). The data are free for non-commercial use, and any use must cite the dataset and the paper above.

**Input files:** [gkeyllorg/gkyl-paper-inp, folder `2026_PRL_tcv_miller_scan`](https://github.com/gkeyllorg/gkyl-paper-inp/tree/master/2026_PRL_tcv_miller_scan).

**Related:** A. C. D. Hoffmann et al., *Towards fully predictive gyrokinetic full-f simulations: validation and triangularity studies in TCV*, [arXiv:2510.11874](https://doi.org/10.48550/arXiv.2510.11874) (2025).

**Code:**
- [Gkeyll](https://github.com/gkeyllorg/gkeyll) ([documentation](https://gkeyll.readthedocs.io)) ran the simulation.
- [postgkyl](https://github.com/gkeyllorg/postgkyl) was used to read the output. The poloidal cut uses Antoine Hoffmann's `gk-rz` mapping.

## What is in `data/`

The density and potential moments of run 00101 were reduced to what the viewer needs, for all 864 frames:
- the poloidal cut at φ_tor = 0 and the outboard-midplane plane;
- fluctuations about the binormal average;
- values stored as 16-bit integers (113 MB in total).

The script that does this is `extract_movie.py`. It needs postgkyl and the raw run, which is not included here. These are processed fields for display, not the original simulation output. For any quantitative use, go to the dataset above.

## Use

Open the live link above, or run it locally (browsers need a local server to read the binary data files):

```bash
./view.sh                 # starts http://127.0.0.1:8765/viewer/ ; stop with Ctrl-C
```

**Controls:**
- play/pause, step, frame scrubber;
- speed (1–60 frames/s, or every N frames). The readout shows how long 1 ms of plasma time takes on screen;
- in/out points and loop;
- quantity (ion density, electron density, potential), colour limit, colormap;
- LCFS (last closed flux surface) and time-stamp toggles.

**Record a movie:** set the in/out points and the speed, then press **● Record in → out**. The browser plays the range and downloads a video (`.mp4` in Safari and recent Chrome, `.webm` otherwise). **Save PNG** saves the current frame.

**Keys:** `space` play/pause · `←`/`→` step (`shift` ×10) · `[`/`]` set in/out · `Home`/`End` go to in/out · `L` loop.

**URL options:** `?frame=600&q=field&fps=24`.

## Notes

- **Frame 0 is the initial state,** with no fluctuations. The turbulence saturates after about 0.3 ms (frame ~150). Frames 432–863 are a statistically steady window.
- **The binormal grid is coarse** (cells of about 14 mm), so blobs look blocky in the midplane panel. That is the simulation grid, not the viewer.
- **Values are clipped before storage:** densities at |δn/n| ≤ 2, the potential at its 99.99th percentile. Colour limits above the clip saturate.
- **Font:** [IBM Plex Mono](https://github.com/IBM/plex) (SIL Open Font License).
