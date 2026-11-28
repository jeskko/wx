from datetime import datetime, timezone

from wx.sources import marine


def test_active_restrictions_only(fixture_json):
    fc = fixture_json("dt_winternav_locations.json")
    winter = {p["name"]: p for p in marine.summarize_locations(fc, datetime(2026, 2, 20, 12, tzinfo=timezone.utc))}
    assert winter["Kemi"]["restriction"] == "IAS 2000 / IA 4000"
    assert "Helsinki" in winter and "Hamina" in winter
    assert list(winter)[0] != "Holmsund"  # Finnish ports first
    closed = {p["name"]: p for p in marine.summarize_locations(fc, datetime(2026, 3, 13, 12, tzinfo=timezone.utc))}
    assert closed["Holmsund"]["closed"] is True and closed["Holmsund"]["suspension"] == "CLOSED_DUE_BAD_WEATHER"
    assert marine.summarize_locations(fc, datetime(2026, 11, 28, tzinfo=timezone.utc)) == []


def test_icebreaker_activity_by_mmsi():
    now = datetime(2026, 2, 20, 12, tzinfo=timezone.utc)
    vessels = [
        {"name": "POLARIS", "mmsi": 230961000, "activities": [{"type": "TOW", "startTime": "2026-02-20T10:00:00Z", "endTime": None}]},  # the tug
        {"name": "POLARIS", "mmsi": 230661000, "activities": [
            {"type": "MOVE", "startTime": "2026-02-20T08:00:00Z", "endTime": "2026-02-20T10:00:00Z"},
            {"type": "LED", "startTime": "2026-02-20T10:00:00Z", "endTime": None, "assistedVessel": {"name": "FINNSKY"}},
        ]},
    ]
    a = marine.summarize_activities(vessels, now)
    assert list(a) == [230661000] and a[230661000] == {"type": "LED", "assisted": "FINNSKY", "comment": None}
