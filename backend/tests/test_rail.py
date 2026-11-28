from wx.sources import rail


def test_summarize_running_trains(fixture_json):
    ts = rail.summarize(fixture_json("dt_trains_graphql.json")["data"])
    assert len(ts) == 12
    assert [t["delay"] or 0 for t in ts] == sorted((t["delay"] or 0 for t in ts), reverse=True)
    t = next(t for t in ts if t["lat"] is not None)
    assert 59 < t["lat"] < 70 and 19 < t["lon"] < 32
    assert all(not (t["from"] or "").endswith(" asema") for t in ts)
    assert {t["commuter"] for t in ts} <= {True, False}
