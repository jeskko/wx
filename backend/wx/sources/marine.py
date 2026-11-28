"""Fintraffic Digitraffic Marine (CC BY 4.0): winter navigation (assistance restrictions, port
suspensions, icebreaker activities and dirways) and AIS positions of the state icebreakers."""

from datetime import datetime, timedelta, timezone

from .. import net
from ..store import iso

MERI = "https://meri.digitraffic.fi"
HEADERS = {"Digitraffic-User": "wx.fi"}

# state icebreakers, matched by MMSI (other ships share some names, e.g. a tug POLARIS)
ICEBREAKERS = {
    230661000: ("Polaris", "FI"),
    230252000: ("Otso", "FI"),
    230251000: ("Kontio", "FI"),
    230290000: ("Urho", "FI"),
    230289000: ("Sisu", "FI"),
    230291000: ("Voima", "FI"),
    230245000: ("Fennica", "FI"),
    212409000: ("Zeus of Finland", "FI"),
    265067000: ("Atle", "SE"),
    265066000: ("Ymer", "SE"),
    265348000: ("Ale", "SE"),
    265068000: ("Frej", "SE"),
}


def _t(s: str | None) -> datetime | None:
    return None if not s else datetime.fromisoformat(s.replace("Z", "+00:00"))


def _active(item: dict, now: datetime) -> bool:
    start, end = _t(item.get("startTime")), _t(item.get("endTime"))
    return start is not None and start <= now and (end is None or end > now)


def summarize_locations(fc: dict, now: datetime) -> list[dict]:
    """Ports / fairways with an assistance restriction or suspension in force now. The API keeps old
    items until the source deletes them, so the time filter matters."""
    out = []
    for f in fc.get("features", []):
        p, g = f.get("properties") or {}, f.get("geometry")
        if not g or g.get("type") != "Point":
            continue
        rs = sorted((r for r in p.get("restrictions") or [] if _active(r, now)), key=lambda r: r["startTime"])
        ss = [s for s in p.get("suspensions") or [] if _active(s, now)]
        if not rs and not ss:
            continue
        lon, lat = g["coordinates"][:2]
        out.append(
            {
                "name": (p.get("name") or "").title(),
                "nat": p.get("nationality"),
                "lat": round(lat, 4),
                "lon": round(lon, 4),
                "restriction": rs[-1]["textCompilation"] if rs else None,
                "since": rs[-1]["startTime"] if rs else None,
                "closed": any(s.get("portsClosed") for s in ss),
                "suspension": ss[0].get("dueTo") if ss else None,
            }
        )
    out.sort(key=lambda x: (x["nat"] != "FI", -x["lat"]))
    return out


def summarize_activities(vessels: list[dict], now: datetime) -> dict[int, dict]:
    """Current activity per icebreaker MMSI: type (LED, LOC, MOVE, TOW, TRANS, STOP, OUT, ...) and the
    assisted ship."""
    out = {}
    for v in vessels:
        if v.get("mmsi") not in ICEBREAKERS:
            continue
        acts = [a for a in v.get("activities") or [] if _active(a, now)]
        if acts:
            a = sorted(acts, key=lambda a: a["startTime"])[-1]
            out[v["mmsi"]] = {"type": a.get("type"), "assisted": (a.get("assistedVessel") or {}).get("name"), "comment": a.get("publicComment")}
    return out


def summarize_dirways(fc: dict) -> list[dict]:
    out = []
    for f in fc.get("features", []):
        g = f.get("geometry") or {}
        if g.get("type") == "LineString" and len(g.get("coordinates", [])) >= 2:
            out.append({"name": (f.get("properties") or {}).get("name"), "line": [[round(lo, 4), round(la, 4)] for lo, la in g["coordinates"]]})
    return out


def icebreaker_positions(now: datetime, max_age: timedelta = timedelta(hours=3)) -> list[dict]:
    out = []
    for mmsi, (name, nat) in ICEBREAKERS.items():
        try:
            fc = net.get_json(f"{MERI}/api/ais/v1/locations", {"mmsi": str(mmsi)}, headers=HEADERS)
        except Exception:
            continue
        for f in fc.get("features", []):
            p = f.get("properties") or {}
            ts = p.get("timestampExternal")
            if not ts or now - datetime.fromtimestamp(ts / 1000, timezone.utc) > max_age:
                continue
            lon, lat = f["geometry"]["coordinates"][:2]
            sog = p.get("sog")
            out.append({"mmsi": mmsi, "name": name, "nat": nat, "lat": round(lat, 4), "lon": round(lon, 4),
                        "sog": None if sog is None or sog >= 102.3 else round(sog, 1), "time": iso(datetime.fromtimestamp(ts / 1000, timezone.utc))})
    return out


def winter_navigation() -> dict:
    now = datetime.now(timezone.utc)
    locs = summarize_locations(net.get_json(f"{MERI}/api/winter-navigation/v2/locations", headers=HEADERS), now)
    acts = summarize_activities(net.get_json(f"{MERI}/api/winter-navigation/v2/vessels", headers=HEADERS).get("vessels", []), now)
    dirways = summarize_dirways(net.get_json(f"{MERI}/api/winter-navigation/v2/dirways", headers=HEADERS))
    # icebreaker positions only matter in the ice season
    ships = icebreaker_positions(now) if (locs or acts) else []
    for s in ships:
        s["activity"] = acts.get(s["mmsi"])
    return {"source": "digitraffic", "updated": iso(now), "ports": locs, "icebreakers": ships, "dirways": dirways}
