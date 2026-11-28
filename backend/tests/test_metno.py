

def test_uv_clear_sky(fixture_json):
    from wx.sources import metno

    r = metno.parse_uv(fixture_json("metno_complete_uv.json"))
    assert r["start"].endswith("Z")
    assert 40 <= len(r["uv"]) <= 70
    assert all(0 <= v < 15 for v in r["uv"])


def test_uv_merge_keeps_todays_earlier_hours():
    from datetime import datetime, timezone

    from wx.sources import metno

    prev = {"start": "2026-06-20T19:00:00Z", "uv": [0, 0, 0, 0.1, 0.5, 1.2, 2.4, 3.8]}
    cur = {"start": "2026-06-21T01:00:00Z", "uv": [1.2, 2.4]}
    since = datetime(2026, 6, 20, 21, tzinfo=timezone.utc)
    m = metno.merge_uv(prev, cur, since)
    assert m["start"] == "2026-06-20T21:00:00Z"
    assert m["uv"] == [0, 0.1, 0.5, 1.2] + [1.2, 2.4]  # prev 21-00 UTC, then cur
    assert metno.merge_uv(None, cur, since) == cur
