"""Sea-level pressure from FMI HARMONIE (surface producer) for the pressure map: hourly fields
plus the high and low pressure centres found in them.

The model's mean sea-level pressure is downloaded once per run on a coarse lat/lon grid
(0.2° × 0.1°, ~11 km), resampled onto a 20 km grid over the map extent and smoothed (mountain
"noise" in reduced pressure makes isobars wiggly). Each hour is packed into a PNG:

  R, G  (hPa − 900) × 100 as a 16-bit big-endian number (R = high byte)
  B     0 = data, 255 = no data (outside the model domain)

The client draws isobars from these with marching squares and shades the 3-hour tendency
(isallobars) from the difference of two frames; see frontend/src/slides/PressureMap.svelte.

Centres are found on a grid that extends past the map, so a low just off the edge is not
mistaken for one on it (centres in that margin are kept, and pinned to the map edge by the
client). A cell is a centre when it is the lowest (highest) within RADIUS_KM, there are no data
gaps within CORE_CELLS of it, at least half of the ring at RADIUS_KM is inside the model domain,
and that ring is on average at least PROMINENCE_HPA higher (lower).
"""

import io
from datetime import datetime, timedelta

import numpy as np
from PIL import Image

from .. import net, proj
from ..netcdf3 import Dataset
from .fields import _times
from .fmi import _fmt
from .tropo import Resampler, latlon_bbox, smooth3

DOWNLOAD = "https://opendata.fmi.fi/download"
PRODUCER = "harmonie_scandinavia_surface"
MISSING = 32700.0
STEP_M = 20000.0
DLON, DLAT = 0.2, 0.1
MARGIN_CELLS = 15  # detection grid reaches 300 km past the map on every side
RADIUS_KM = 300.0
PROMINENCE_HPA = 1.0
CORE_CELLS = 3  # no data gaps within 60 km of a centre
BASE_HPA = 900.0


def download(origin: datetime, start: datetime, end: datetime, bbox: tuple[float, float, float, float]) -> bytes:
    lon0, lat0, lon1, lat1 = bbox
    nx = int(round((lon1 - lon0) / DLON)) + 1
    ny = int(round((lat1 - lat0) / DLAT)) + 1
    return net.get_bytes(
        DOWNLOAD,
        {
            "producer": PRODUCER,
            "param": "Pressure",  # mean sea-level pressure in this producer
            "bbox": f"{lon0},{lat0},{lon1},{lat1}",
            "origintime": _fmt(origin),
            "starttime": _fmt(start),
            "endtime": _fmt(end),
            "timestep": "60",
            "levels": "0",
            "format": "netcdf",
            "projection": "EPSG:4326",
            "gridsize": f"{nx},{ny}",
        },
    )


def parse(nc: bytes) -> tuple[list[datetime], np.ndarray, np.ndarray, np.ndarray]:
    """(times, lats, lons, hPa[time, lat, lon]) with NaN outside the model domain."""
    ds = Dataset(nc)
    lats = np.array(ds.variables["lat"].values(), dtype=np.float64)
    lons = np.array(ds.variables["lon"].values(), dtype=np.float64)
    var = next(v for n, v in ds.variables.items() if n.startswith("air_pressure_at_sea_level"))
    times = _times(ds, var.dims[0])
    a = np.frombuffer(var.values(), dtype=np.float32).astype(np.float64).reshape(len(times), len(lats), len(lons))
    a[a == MISSING] = np.nan
    return times, lats, lons, a / 100.0


def smooth(a: np.ndarray, passes: int = 2) -> np.ndarray:
    for _ in range(passes):
        a = smooth3(a)
    return a


def centres(p: np.ndarray, step_m: float = STEP_M) -> list[tuple[str, int, int, float]]:
    """High/low centres of a (ny, nx) field: [(kind 'H'|'L', j, i, hPa)], strongest first."""
    r = int(round(RADIUS_KM * 1000 / step_m))
    ny, nx = p.shape
    out: list[tuple[str, int, int, float]] = []
    # pad with "no data" so every cell can be a window centre; the ring rule below decides
    padded = np.pad(p, r, constant_values=np.nan)
    win = np.lib.stride_tricks.sliding_window_view(padded, (2 * r + 1, 2 * r + 1))  # (ny, nx, w, w)
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    dist = np.hypot(yy, xx)
    disc = dist <= r
    ring = (dist > r - 1.5) & disc
    core = dist <= CORE_CELLS
    nan = np.isnan(win)
    with np.errstate(invalid="ignore", divide="ignore"):
        # the window may run off the model domain (deep lows sit near its edge), but not the
        # centre's surroundings: a field falling towards the domain edge is no centre
        ring_ok = (ring & ~nan).sum(axis=(2, 3))
        valid = ~(core & nan).any(axis=(2, 3)) & (ring_ok >= ring.sum() / 2)
        centre = p
        wmin = np.where(disc & ~nan, win, np.inf).min(axis=(2, 3))
        wmax = np.where(disc & ~nan, win, -np.inf).max(axis=(2, 3))
        ring_mean = np.where(ring & ~nan, win, 0.0).sum(axis=(2, 3)) / ring_ok
    for kind, hit in (
        ("L", valid & (centre <= wmin) & (ring_mean - centre >= PROMINENCE_HPA)),
        ("H", valid & (centre >= wmax) & (centre - ring_mean >= PROMINENCE_HPA)),
    ):
        for j, i in zip(*np.nonzero(hit)):
            jj, ii = int(j), int(i)
            # flat bottoms give several equal cells: keep the first
            if any(k == kind and (jj - b) ** 2 + (ii - c) ** 2 <= r * r for k, b, c, _ in out):
                continue
            out.append((kind, jj, ii, float(p[jj, ii])))
    out.sort(key=lambda c: -abs(c[3] - 1013.0))
    return out


def pack_png(p: np.ndarray) -> bytes:
    nan = np.isnan(p)
    v = np.clip(np.round((np.nan_to_num(p, nan=BASE_HPA) - BASE_HPA) * 100), 0, 65535).astype(np.uint16)
    rgb = np.stack([(v >> 8).astype(np.uint8), (v & 255).astype(np.uint8), np.where(nan, 255, 0).astype(np.uint8)], axis=-1)
    buf = io.BytesIO()
    Image.fromarray(rgb, "RGB").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


class Baker:
    """Resamplers for the detection grid (map + margin) and the slice of it the map shows."""

    def __init__(self, extent: tuple[float, float, float, float], step_m: float = STEP_M):
        m = MARGIN_CELLS * step_m
        x0, y0, x1, y1 = extent
        self.extent = extent
        self.step = step_m
        self.big = Resampler((x0 - m, y0 - m, x1 + m, y1 + m), step_m)
        self.nx = int(round((x1 - x0) / step_m))
        self.ny = int(round((y1 - y0) / step_m))
        self.bbox = latlon_bbox(self.big.extent)

    def frames(self, nc: bytes) -> list[tuple[datetime, bytes, list[dict]]]:
        times, lats, lons, hpa = parse(nc)
        out = []
        m = MARGIN_CELLS
        for k, t in enumerate(times):
            big = smooth(self.big.sample(lats, lons, hpa[k]))
            found = []
            for kind, j, i, v in centres(big, self.step):
                # centres in the margin are kept too: the map pins them to its edge
                x = self.big.extent[0] + (i + 0.5) * self.step
                y = self.big.extent[3] - (j + 0.5) * self.step
                lat, lon = proj.inverse(x, y)
                found.append(
                    {"kind": kind, "x": round(x), "y": round(y), "lat": round(lat, 2), "lon": round(lon, 2), "hpa": round(v, 1)}
                )
            out.append((t, pack_png(big[m : m + self.ny, m : m + self.nx]), found))
        return out

    def meta(self) -> dict:
        return {
            "extent": list(self.extent),
            "step": self.step,
            "nx": self.nx,
            "ny": self.ny,
            "order": "row-major, north row first (image order); cell centres",
            "encoding": {
                "p": f"R*256+G = (hPa - {BASE_HPA:g}) * 100; B = 255: no data",
                "smoothing": "two 3x3 passes on the 20 km grid",
            },
        }


def window(origin: datetime, now: datetime, hours: int) -> tuple[datetime, datetime]:
    """From 3 h before the current hour (for the tendency) to `hours` ahead, within the run."""
    h = now.replace(minute=0, second=0, microsecond=0)
    return max(origin, h - timedelta(hours=3)), h + timedelta(hours=hours)
