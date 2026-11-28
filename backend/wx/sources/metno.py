"""MET Norway locationforecast 2.0 (global) — fallback outside FMI's forecast area."""

from .. import net, symbols

URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact"


def forecast(lat: float, lon: float) -> list[dict]:
    # MET Norway asks for max 4 decimals in coordinates
    return parse(net.get_json(URL, {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}"}))


def _int(v):
    return None if v is None else int(round(v))


def parse(d: dict) -> list[dict]:
    """Steps are hourly for ~2.5 days, then 6-hourly; `h` tells the step length."""
    steps = []
    for step in d["properties"]["timeseries"]:
        data = step["data"]
        det = data["instant"]["details"]
        if "next_1_hours" in data:
            nxt, hours = data["next_1_hours"], 1
        elif "next_6_hours" in data:
            nxt, hours = data["next_6_hours"], 6
        else:
            continue
        steps.append(
            {
                "time": step["time"],
                "h": hours,
                "t": det.get("air_temperature"),
                "feels": None,
                "ws": det.get("wind_speed"),
                "wg": det.get("wind_speed_of_gust"),
                "wd": _int(det.get("wind_from_direction")),
                "rh": _int(det.get("relative_humidity")),
                "pr": nxt.get("details", {}).get("precipitation_amount"),
                "pop": None,
                "cloud": _int(det.get("cloud_area_fraction")),
                "p": det.get("air_pressure_at_sea_level"),
                "sym": symbols.from_metno(nxt.get("summary", {}).get("symbol_code")),
            }
        )
    return steps


NOWCAST_URL = "https://api.met.no/weatherapi/nowcast/2.0/complete"


def nowcast(lat: float, lon: float) -> dict:
    """Radar nowcast (Nordic area): precipitation rate every 5 min for ~90 min."""
    return parse_nowcast(net.get_json(NOWCAST_URL, {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}"}))


def parse_nowcast(d: dict) -> dict:
    props = d["properties"]
    steps = []
    for st in props["timeseries"]:
        r = st["data"]["instant"]["details"].get("precipitation_rate")
        if r is not None:
            steps.append([st["time"], round(r, 1)])
    return {"coverage": props.get("meta", {}).get("radar_coverage"), "updated": props.get("meta", {}).get("updated_at"), "steps": steps}


# The clear-sky UV index is only in the "complete" product (hourly part, ~2.5 days)
COMPLETE_URL = "https://api.met.no/weatherapi/locationforecast/2.0/complete"


def uv(lat: float, lon: float) -> dict:
    return parse_uv(net.get_json(COMPLETE_URL, {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}"}))


def parse_uv(d: dict) -> dict:
    """{start, uv: [hourly clear-sky UV index]} over the contiguous hourly steps."""
    from datetime import datetime, timedelta

    start = None
    vals: list[float] = []
    for step in d["properties"]["timeseries"]:
        v = step["data"]["instant"]["details"].get("ultraviolet_index_clear_sky")
        if v is None or "next_1_hours" not in step["data"]:
            break
        t = datetime.fromisoformat(step["time"].replace("Z", "+00:00"))
        if start is None:
            start = t
        elif t != start + timedelta(hours=len(vals)):
            break
        vals.append(round(v, 1))
    return {"start": start.strftime("%Y-%m-%dT%H:%M:%SZ") if start else None, "uv": vals}


def merge_uv(prev: dict | None, cur: dict, since) -> dict:
    """Prepend prev's hourly values from `since` (UTC datetime) up to cur's start."""
    from datetime import datetime, timedelta

    if not prev or not prev.get("start") or not cur.get("start"):
        return cur
    p0 = datetime.fromisoformat(prev["start"].replace("Z", "+00:00"))
    c0 = datetime.fromisoformat(cur["start"].replace("Z", "+00:00"))
    head: list[float] = []
    t = max(p0, since)
    while t < c0:
        i = int((t - p0).total_seconds() // 3600)
        if i >= len(prev["uv"]):
            return cur  # gap: don't stitch
        head.append(prev["uv"][i])
        t += timedelta(hours=1)
    if not head:
        return cur
    start = c0 - timedelta(hours=len(head))
    return {"start": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "uv": head + cur["uv"]}
