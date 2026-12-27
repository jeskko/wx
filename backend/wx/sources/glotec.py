"""Observed MUF for the HF slide's paths: NOAA SWPC GloTEC's F2 layer put into VOACAP's MUF calculation.

GloTEC (public domain, a new map every 10 min, ~25 min behind) assimilates GNSS and COSMIC-2 data into
an ionosphere model on a 5° × 2.5° grid. Each point has the F2 peak density NmF2 (el/m³), its height
hmF2 (km) and quality_flag: the mean number of F-region observations behind the profile, capped at 5.
At 0 there were none and the model relaxes to climatology, so such a point says nothing about now.

VOACAP works from monthly median F2 maps and a smoothed sunspot number, so it cannot see the F layer
staying depleted for days after a storm. Here the same engine is run twice for the same moment: as it
is, and with foF2 and hmF2 at its F2 control points replaced by GloTEC's. Both figures are then the
same quantity (E and F1 layers, hop geometry and all), and their difference is the ionosphere's.

The forecast itself keeps the smoothed sunspot number. GloTEC over Europe fitted an effective one of
about 47 in Dec 2026 (81 predicted), but against 400 000 WSPR sending/listening pairs of that month a
lower or daily number predicted receptions worse on 20 m and only ~2 % better (log loss) on 40 m:
signals get through above the basic MUF, and the higher number happens to make up for it.

The result is our own derived value, not a NOAA product.
"""

import math
from datetime import datetime, timezone

import numpy as np

from .. import net
from ..store import iso
from ..vendor.dvoacap.path_geometry import GeoPoint
from ..vendor.dvoacap.prediction_engine import PredictionEngine
from . import hf

# Plausible F2 peaks: height in km, density in el/m³ (foF2 0.9 to 28 MHz). In 6 % of the maps of Dec 2026
# the assimilation overshot to about zero density in a patch of cells (hmF2 of -832 km seen), nearly
# always over Scandinavia on winter nights. Cells around such a hole look valid but are dragged down
# too, so nothing within HOLE_MARGIN cells of one is used.
HM_RANGE = (150.0, 600.0)
NM_RANGE = (1e10, 1e13)

HOLE_MARGIN = 2

LIST = f"{hf.SWPC}/products/glotec/geojson_2d_urt.json"


class Grid:
    """The F2 layer on GloTEC's regular grid (cell centres, longitude wraps)."""

    def __init__(self, doc: dict):
        self.time = datetime.fromisoformat(doc["time_tag"].replace("Z", "+00:00"))
        feats = doc["features"]
        self.lons = np.array(sorted({f["geometry"]["coordinates"][0] for f in feats}), float)
        self.lats = np.array(sorted({f["geometry"]["coordinates"][1] for f in feats}), float)
        shape = (len(self.lats), len(self.lons))
        if len(feats) != shape[0] * shape[1] or min(shape) < 2:
            raise ValueError(f"glotec: {len(feats)} points do not fill a {shape} grid")
        self.nm = np.full(shape, np.nan)
        self.hm = np.full(shape, np.nan)
        self.q = np.zeros(shape, int)
        for f in feats:
            lon, lat = f["geometry"]["coordinates"][:2]
            p = f["properties"]
            j, i = int(np.searchsorted(self.lats, lat)), int(np.searchsorted(self.lons, lon))
            nm, hm = p.get("NmF2") or 0, p.get("hmF2") or 0
            if HM_RANGE[0] <= hm <= HM_RANGE[1] and NM_RANGE[0] <= nm <= NM_RANGE[1]:
                self.nm[j, i], self.hm[j, i] = nm, hm
                self.q[j, i] = p.get("quality_flag") or 0
        hole = np.isnan(self.nm)
        for j, i in np.argwhere(hole):
            rows = slice(max(0, j - HOLE_MARGIN), j + HOLE_MARGIN + 1)
            cols = [(i + k) % shape[1] for k in range(-HOLE_MARGIN, HOLE_MARGIN + 1)]
            self.nm[rows, cols] = np.nan

    def at(self, lat: float, lon: float) -> tuple[float, float, int]:
        """(foF2 MHz, hmF2 km) interpolated to a point in degrees, and the nearest cell's quality flag.
        foF2 is NaN next to a hole."""
        y = min(max((lat - self.lats[0]) / (self.lats[1] - self.lats[0]), 0.0), len(self.lats) - 1.0)
        x = ((lon - self.lons[0]) % 360) / (self.lons[1] - self.lons[0])
        n = len(self.lons)
        j, i = min(int(y), len(self.lats) - 2), int(x) % n
        fy, fx = y - j, x - int(x)
        w = np.array([[(1 - fy) * (1 - fx), (1 - fy) * fx], [fy * (1 - fx), fy * fx]])
        cell = np.ix_([j, j + 1], [i, (i + 1) % n])
        nm, hm = float((self.nm[cell] * w).sum()), float((self.hm[cell] * w).sum())
        fo = 8.98e-6 * math.sqrt(nm) if nm > 0 else math.nan
        return fo, hm, int(self.q[round(y), round(x) % n])


def f2_points(eng: PredictionEngine) -> list:
    """The control points whose F2 layer decides the engine's circuit MUF: the midpoint, or on paths
    over 4000 km the points 2000 km from each end (the lower foF2 of the two controls)."""
    pts = eng._control_points
    return [pts[1], pts[3]] if len(pts) == 5 else [pts[len(pts) // 2]]


def path_mufs(eng: PredictionEngine, rx: tuple[float, float], grid: Grid) -> tuple[float, float, int] | None:
    """(MUF from the monthly median, MUF with the observed F2 layer, lowest quality flag) at the map's time."""
    t = grid.time
    eng.params.month = t.month
    eng.predict(GeoPoint(lat=math.radians(rx[0]), lon=math.radians(rx[1])), (t.hour + t.minute / 60) / 24, [14.15])
    median = float(eng.circuit_muf.muf)
    quality = []
    for p in f2_points(eng):
        fo, hm, q = grid.at(math.degrees(p.location.latitude), math.degrees(p.location.longitude))
        if not (math.isfinite(fo) and math.isfinite(hm)):
            return None
        ratio = p.f2.hm / p.f2.ym
        p.f2.fo = fo + 0.5 * p.gyro_freq  # as the engine does: the extraordinary wave
        p.f2.hm = hm
        p.f2.ym = hm / ratio
        quality.append(q)
    eng._create_iono_profiles()
    observed = float(eng.muf_calculator.compute_circuit_muf(eng._profiles).muf)
    if not (math.isfinite(median) and math.isfinite(observed)):
        return None
    return median, observed, min(quality)


def fetch(ssn: float) -> dict:
    """Observed MUF per HF region from the newest map; muf is None where the map is unusable."""
    maps = [m for m in net.get_json(LIST) if m.get("url") and m.get("time_tag")]
    if not maps:
        raise RuntimeError("glotec: empty map list")
    newest = max(maps, key=lambda m: m["time_tag"])
    grid = Grid(net.get_json(hf.SWPC + newest["url"]))
    eng = PredictionEngine()
    eng.params.tx_location = GeoPoint(lat=math.radians(hf.TX[0]), lon=math.radians(hf.TX[1]))
    eng.params.ssn = ssn
    regions = []
    for rid, _, _, lat, lon in hf.REGIONS:
        m = path_mufs(eng, (lat, lon), grid)
        regions.append({
            "id": rid,
            "muf": round(m[1], 1) if m else None,
            "median_muf": round(m[0], 1) if m else None,
            "observed": bool(m and m[2] > 0),  # False: no observations near a control point, model only
        })
    return {"updated": iso(datetime.now(timezone.utc)), "time": iso(grid.time), "source": "wx.fi from NOAA SWPC GloTEC", "regions": regions}
