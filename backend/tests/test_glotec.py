import math

import pytest

from wx.sources import glotec, hf
from wx.vendor.dvoacap.path_geometry import GeoPoint
from wx.vendor.dvoacap.prediction_engine import PredictionEngine


def fof2_to_nm(mhz: float) -> float:
    return (mhz / 8.98e-6) ** 2


def doc(fof2=lambda lat, lon: 5.0, hm=lambda lat, lon: 300.0, q=lambda lat, lon: 3) -> dict:
    lats = [-88.75 + 2.5 * j for j in range(72)]
    lons = [-177.5 + 5 * i for i in range(72)]
    return {
        "time_tag": "2026-12-27T11:35:00Z",
        "features": [
            {"geometry": {"coordinates": [lon, lat]},
             "properties": {"NmF2": fof2_to_nm(fof2(lat, lon)), "hmF2": hm(lat, lon), "quality_flag": q(lat, lon)}}
            for lat in lats for lon in lons
        ],
    }


def engine() -> PredictionEngine:
    e = PredictionEngine()
    e.params.tx_location = GeoPoint(lat=math.radians(hf.TX[0]), lon=math.radians(hf.TX[1]))
    e.params.ssn = 80.0
    return e


def test_grid_interpolates_and_wraps_at_the_date_line():
    g = glotec.Grid(doc(hm=lambda lat, lon: 300 + lat))
    fo, hm, q = g.at(61.0, 180.0)
    assert (round(fo, 3), round(hm, 3), q) == (5.0, 361.0, 3)


def test_nothing_is_read_near_a_density_hole():
    # as over Scandinavia on 2026-12-17: one absurd cell, plausible-looking neighbours
    g = glotec.Grid(doc(hm=lambda lat, lon: -832.0 if (lat, lon) == (61.25, 17.5) else 300.0))
    assert math.isnan(g.at(61.25, 17.5)[0])
    assert math.isnan(g.at(61.25, 27.5)[0])
    assert g.at(61.25, 40.0)[0] == pytest.approx(5.0)


def test_incomplete_grid_is_refused():
    d = doc()
    d["features"].pop()
    with pytest.raises(ValueError):
        glotec.Grid(d)


def test_the_medians_own_f2_layer_gives_the_median_muf_back():
    e = engine()
    for rid, lat, lon in (("nordic", 59.91, 10.75), ("eu-s", 40.42, -3.70), ("jp", 35.68, 139.69)):
        glotec.path_mufs(e, (lat, lon), glotec.Grid(doc()))
        # a map that holds the engine's own foF2 and hmF2 at the control points
        pts = {}
        e.predict(GeoPoint(lat=math.radians(lat), lon=math.radians(lon)), (11 + 35 / 60) / 24, [14.15])
        for p in glotec.f2_points(e):
            pts[math.degrees(p.location.latitude)] = (p.f2.fo - 0.5 * p.gyro_freq, p.f2.hm, 5)
        fake = glotec.Grid(doc())
        fake.at = lambda la, lo: pts[min(pts, key=lambda k: abs(k - la))]
        median, observed, q = glotec.path_mufs(e, (lat, lon), fake)
        assert observed == pytest.approx(median, rel=0.01), rid
        assert q == 5


def test_a_denser_f2_layer_raises_the_muf_and_quality_is_the_worst_point():
    e = engine()
    low = glotec.path_mufs(e, (40.42, -3.70), glotec.Grid(doc(fof2=lambda *_: 6.0)))
    high = glotec.path_mufs(e, (40.42, -3.70), glotec.Grid(doc(fof2=lambda *_: 9.0)))
    assert high[1] > low[1] * 1.3
    assert high[0] == low[0]
    # Japan has two control points; one of them unobserved
    jp = glotec.path_mufs(e, (35.68, 139.69), glotec.Grid(doc(q=lambda lat, lon: 0 if lon > 90 else 4)))
    assert jp[2] == 0
