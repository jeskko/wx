import io

import numpy as np
from PIL import Image

from wx.sources import pressure


def _bowl(ny=60, nx=80, cj=30, ci=40, depth=-20.0, base=1010.0, width=10.0):
    yy, xx = np.mgrid[0:ny, 0:nx]
    return base + depth * np.exp(-((yy - cj) ** 2 + (xx - ci) ** 2) / (2 * width**2))


def test_finds_low_and_high():
    p = _bowl() + _bowl(cj=20, ci=10, depth=15.0, base=0.0)
    found = pressure.centres(p)
    kinds = {(k, j, i) for k, j, i, _ in found}
    assert ("L", 30, 40) in kinds
    assert ("H", 20, 10) in kinds
    assert len(found) == 2
    assert found[0][0] == "L"  # deeper anomaly first


def test_flat_field_has_no_centres():
    assert pressure.centres(np.full((50, 50), 1013.0)) == []


def test_gradient_into_data_gap_is_not_a_centre():
    # pressure falls towards a no-data region: the lowest valid cell borders the gap
    yy, xx = np.mgrid[0:50, 0:50]
    p = 1000.0 + xx * 0.5
    p[:, :5] = np.nan
    assert pressure.centres(p) == []


def test_low_near_gap_is_kept():
    p = _bowl(ny=60, nx=60, cj=30, ci=20)
    p[:, :8] = np.nan  # gap 12 cells from the centre: most of the ring is still there
    assert [(k, j, i) for k, j, i, _ in pressure.centres(p)] == [("L", 30, 20)]


def test_png_round_trip():
    p = np.array([[950.25, 1013.0], [np.nan, 1049.99]])
    rgb = np.asarray(Image.open(io.BytesIO(pressure.pack_png(p))).convert("RGB")).astype(int)
    v = 900 + (rgb[..., 0] * 256 + rgb[..., 1]) / 100
    assert rgb[1, 0, 2] == 255 and rgb[0, 0, 2] == 0
    assert np.allclose(v[0], [950.25, 1013.0]) and abs(v[1, 1] - 1049.99) < 0.006


def test_window_starts_three_hours_back_within_run():
    from datetime import datetime, timezone

    origin = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)
    s, e = pressure.window(origin, datetime(2026, 12, 1, 13, 40, tzinfo=timezone.utc), 48)
    assert s == datetime(2026, 12, 1, 10, tzinfo=timezone.utc)
    assert e == datetime(2026, 12, 3, 13, tzinfo=timezone.utc)
    s, _ = pressure.window(origin, datetime(2026, 12, 1, 10, 5, tzinfo=timezone.utc), 48)
    assert s == origin
