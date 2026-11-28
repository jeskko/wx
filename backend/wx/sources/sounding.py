"""FMI radiosonde soundings (Jokioinen, Sodankylä): parse the 2-s ascent, thin it to fixed pressure
levels and derive the usual numbers (freezing level, 850/700/500 hPa temperatures, inversions, moist
layers). Positions, pressure and wind stop 35 minutes into the flight (7-12 km); the rest of the
ascent has only temperature/humidity rows without height, which can't be placed and are ignored."""

import math
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from ..store import iso
from .fmi_xml import NS, _num, check_exception

FIELDS = {"PAP_PT1S_AVG": "p", "TAP_PT1S_AVG": "t", "TDP_PT1S_AVG": "td", "WSP_PT1S_AVG": "ws", "WDP_PT1S_AVG": "wd"}
# output levels: every 10 hPa down to 100 hPa (FMI's open data ends at 7-12 km anyway)
LEVELS = list(range(1050, 99, -10))


def parse(xml: bytes) -> list[dict]:
    """One dict per ascent: station, launch time, rows [p, z, t, td, ws, wd] in ascending height."""
    root = ET.fromstring(xml)
    check_exception(root)
    out = []
    for m in root.findall("wfs:member", NS):
        name = None
        for n in m.iter("{%s}name" % NS["gml"]):
            if (n.get("codeSpace") or "").endswith("/name"):
                name = (n.text or "").strip()
        tp = m.find(".//gml:timePosition", NS)
        fields = [f.get("name") for f in m.iter("{%s}field" % NS["swe"])]
        pos = m.find(".//gmlcov:positions", NS)
        val = m.find(".//gml:doubleOrNilReasonTupleList", NS)
        if pos is None or val is None or not fields or tp is None:
            continue
        pt, vt = (pos.text or "").split(), (val.text or "").split()
        nf = len(fields)
        rows = []
        for i in range(len(pt) // 4):
            z = float(pt[4 * i + 2])
            v = {fields[j]: _num(vt[i * nf + j]) for j in range(nf)}
            r = {FIELDS[k]: v.get(k) for k in FIELDS}
            if r["p"] is None or r["t"] is None:
                continue
            rows.append((r["p"], z, r["t"], r["td"], r["ws"], r["wd"]))
        if len(rows) < 50:
            continue
        lat, lon = float(pt[0]), float(pt[1])
        out.append({"name": name, "lat": round(lat, 4), "lon": round(lon, 4), "time": tp.text.strip(), "rows": rows})
    return out


def _interp(rows: list[tuple], p: float) -> tuple | None:
    """Values at pressure p, interpolated in log p between the two samples around it."""
    for a, b in zip(rows, rows[1:]):
        if a[0] >= p >= b[0] and a[0] != b[0]:
            f = (math.log(a[0]) - math.log(p)) / (math.log(a[0]) - math.log(b[0]))
            lerp = lambda x, y: None if x is None or y is None else x + (y - x) * f  # noqa: E731
            # wind direction: interpolate the vector, not the angle
            wd = None
            if None not in (a[4], a[5], b[4], b[5]):
                u = lerp(-a[4] * math.sin(math.radians(a[5])), -b[4] * math.sin(math.radians(b[5])))
                v = lerp(-a[4] * math.cos(math.radians(a[5])), -b[4] * math.cos(math.radians(b[5])))
                wd = (math.degrees(math.atan2(-u, -v)) + 360) % 360
            return (p, lerp(a[1], b[1]), lerp(a[2], b[2]), lerp(a[3], b[3]), lerp(a[4], b[4]), wd)
    return None


def thin(rows: list[tuple]) -> list[list]:
    """The surface sample, then the fixed LEVELS the ascent reached; rounded for JSON."""
    def rnd(r):
        p, z, t, td, ws, wd = r
        return [round(p, 1), round(z), round(t, 1), None if td is None else round(td, 1), None if ws is None else round(ws, 1), None if wd is None else round(wd)]

    out = [rnd(rows[0])]
    for p in LEVELS:
        if p >= rows[0][0]:
            continue
        r = _interp(rows, p)
        if r:
            out.append(rnd(r))
    return out


def derive(rows: list[tuple]) -> dict:
    """T at 850/700/500 hPa, 0 °C crossings (the lowest is the freezing level), temperature inversions
    (layers where it gets warmer upwards, ≥ 1 °C) and moist layers (dew point within 2 °C: likely cloud).
    FMI's open data ends at 7-12 km, so nothing above that is derived."""
    at = lambda p: _interp(rows, p)  # noqa: E731
    tp = {k: (None if not at(p) else round(at(p)[2], 1)) for k, p in (("t850", 850), ("t700", 700), ("t500", 500))}
    zero = []
    for a, b in zip(rows, rows[1:]):
        if (a[2] > 0) != (b[2] > 0):
            zero.append(round(a[1] + (b[1] - a[1]) * (a[2] / (a[2] - b[2]))))
    # inversions below 5 km, on a 50 m smoothed profile
    inv, base = [], None
    prof = [r for r in rows if r[1] < 5000]
    for a, b in zip(prof, prof[1:]):
        warming = b[2] > a[2]
        if warming and base is None:
            base = a
        elif not warming and base is not None:
            if a[2] - base[2] >= 1.0:
                inv.append({"base": round(base[1]), "top": round(a[1]), "dt": round(a[2] - base[2], 1)})
            base = None
    # moist (cloud) layers, at least 200 m thick
    moist, start = [], None
    for r in rows:
        wet = r[3] is not None and r[2] - r[3] <= 2.0
        if wet and start is None:
            start = r
        elif not wet and start is not None:
            if r[1] - start[1] >= 200:
                moist.append({"base": round(start[1]), "top": round(r[1])})
            start = None
    if start is not None and rows[-1][1] - start[1] >= 200:
        moist.append({"base": round(start[1]), "top": round(rows[-1][1])})
    return {
        **tp,
        "zero": zero[:3],
        "inversions": inv[:3],
        "moist": moist[:4],
        "top": {"p": round(rows[-1][0], 1), "z": round(rows[-1][1])},
    }


def soundings(xml: bytes) -> list[dict]:
    """The latest ascent per station."""
    latest: dict[str, dict] = {}
    for s in parse(xml):
        rows = sorted(s["rows"], key=lambda r: r[1])
        # keep the ascent only (pressure must fall); drop the descent after burst
        asc, pmin = [], 1e9
        for r in rows:
            if r[0] < pmin:
                asc.append(r)
                pmin = r[0]
        if s["name"] not in latest or s["time"] > latest[s["name"]]["time"]:
            latest[s["name"]] = {**{k: s[k] for k in ("name", "lat", "lon", "time")}, "levels": thin(asc), **derive(asc)}
    return sorted(latest.values(), key=lambda x: x["lat"])
