from wx.sources import sounding


def test_parse_real_ascent(fixture_bytes):
    ss = sounding.soundings(fixture_bytes("fmi_sounding.xml"))
    assert len(ss) == 1
    s = ss[0]
    assert s["name"] == "Jokioinen Ilmala" and s["time"] == "2026-11-28T12:00:00Z"
    p = [lv[0] for lv in s["levels"]]
    assert p == sorted(p, reverse=True) and p[0] > 1000 and s["levels"][1][0] == 1020
    assert -5 < s["t850"] < 0 and -35 < s["t500"] < -25
    assert s["top"]["z"] > 10000


def test_derive_inversion_zero_and_moist_layer():
    # surface -10 °C, inversion to -2 °C at 300-600 m, then -6 K/km; moist 1000-1600 m
    rows = []
    for z in range(0, 6001, 50):
        t = -10 + 8 * min(1, max(0, (z - 300) / 300)) - 6 * max(0, z - 600) / 1000 + (12 if 2000 <= z <= 2400 else 0)
        td = t - (1 if 1000 <= z <= 1600 else 8)
        p = 1013 * (1 - 2.25577e-5 * z) ** 5.25588
        rows.append((p, z, t, td, 5.0, 270.0))
    d = sounding.derive(rows)
    assert d["inversions"][0]["base"] == 300 and d["inversions"][0]["top"] == 600 and d["inversions"][0]["dt"] == 8
    assert d["moist"] == [{"base": 1000, "top": 1650}]
    assert len(d["zero"]) == 2  # the warm layer at 2.0-2.4 km crosses 0 °C twice
