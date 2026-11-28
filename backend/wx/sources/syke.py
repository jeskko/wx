"""SYKE (Finnish Environment Institute) open data: lake / river surface water temperature and ice
thickness from the hydrology OData API. CC BY 4.0, "Lähde: Suomen ympäristökeskus (Syke)"."""

from datetime import datetime, timedelta, timezone

from .. import net

HYDRO = "https://rajapinnat.ymparisto.fi/api/Hydrologiarajapinta/1.2/odata"

# Jaanpaksuus flags (Lippu): total ice, clear ("steel") ice, snow on the ice, ice too weak to measure
ICE_TOTAL, ICE_CLEAR, ICE_SNOW, ICE_WEAK = 41, 113, 37, 43


def dms(s: str | None) -> float | None:
    """SYKE's DDMMSS strings -> degrees."""
    if not s or len(s) < 6 or not s.isdigit():
        return None
    return round(int(s[:-4]) + int(s[-4:-2]) / 60 + int(s[-2:]) / 3600, 4)


def _num(v) -> float | None:
    try:
        return None if v is None else float(v)
    except (TypeError, ValueError):
        return None


def _get(entity: str, params: dict) -> list[dict]:
    """All pages of an OData query."""
    out: list[dict] = []
    url, p = f"{HYDRO}/{entity}", dict(params)
    for _ in range(20):
        d = net.get_json(url, p)
        out += d.get("value", [])
        nxt = d.get("odata.nextLink")
        if not nxt:
            break
        url, p = nxt, None
    return out


def sites(suure_id: int) -> dict[int, dict]:
    rows = _get("Paikka", {"$filter": f"Suure_Id eq {suure_id}", "$top": "1000"})
    out = {}
    for r in rows:
        lat, lon = dms(r.get("KoordLat")), dms(r.get("KoordLong"))
        if lat is None or lon is None:
            continue
        out[r["Paikka_Id"]] = {
            "name": (r.get("Nimi") or "").strip(),
            "lake": (r.get("JarviNimi") or "").strip() or None,
            "mun": (r.get("KuntaNimi") or "").strip() or None,
            "lat": lat,
            "lon": lon,
        }
    return out


def _since(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).strftime("datetime'%Y-%m-%dT00:00:00'")


def summarize_temps(rows: list[dict], meta: dict[int, dict]) -> list[dict]:
    latest: dict[int, dict] = {}
    for r in rows:
        v = _num(r.get("Arvo"))
        if v is None or r["Paikka_Id"] not in meta:
            continue
        if r["Paikka_Id"] not in latest or r["Aika"] > latest[r["Paikka_Id"]]["Aika"]:
            latest[r["Paikka_Id"]] = {**r, "v": v}
    out = [{**meta[k], "id": k, "date": r["Aika"][:10], "t": round(r["v"], 1)} for k, r in latest.items()]
    out.sort(key=lambda x: -x["lat"])
    return out


def summarize_ice(rows: list[dict], meta: dict[int, dict]) -> list[dict]:
    """Latest measuring day per site: total and clear ice, snow on the ice, or 'weak ice'."""
    days: dict[int, str] = {}
    for r in rows:
        if r["Paikka_Id"] in meta and r["Aika"] > days.get(r["Paikka_Id"], ""):
            days[r["Paikka_Id"]] = r["Aika"]
    out = []
    for k, day in days.items():
        vals = {r["Lippu_Id"]: _num(r.get("Arvo")) for r in rows if r["Paikka_Id"] == k and r["Aika"] == day}
        ice = vals.get(ICE_TOTAL)
        weak = ICE_WEAK in vals and not ice
        if ice is None and not weak:
            continue
        out.append(
            {
                **meta[k],
                "id": k,
                "date": day[:10],
                "ice": None if ice is None else int(ice),
                "clear": None if vals.get(ICE_CLEAR) is None else int(vals[ICE_CLEAR]),
                "snow": None if vals.get(ICE_SNOW) is None else int(vals[ICE_SNOW]),
                "weak": weak,
            }
        )
    out.sort(key=lambda x: -x["lat"])
    return out


def drop_iced_warm(temps: list[dict], ice: list[dict], km: float = 3.0, warm: float = 4.0) -> list[dict]:
    """Loggers left out of the water read the air: drop a reading above 4 °C where ice was measured
    within 3 km (e.g. Kilpisjärvi at +15 °C with 11 cm of ice)."""
    from ..geo import haversine_km

    return [t for t in temps if not (t["t"] > warm and any(haversine_km(t["lat"], t["lon"], i["lat"], i["lon"]) < km for i in ice))]


def lakes() -> dict:
    tmeta, imeta = sites(11), sites(9)
    temps = summarize_temps(_get("LampoPintavesi", {"$filter": f"Aika ge {_since(7)}", "$top": "5000"}), tmeta)
    ice = summarize_ice(_get("Jaanpaksuus", {"$filter": f"Aika ge {_since(21)}", "$top": "5000"}), imeta)
    temps = drop_iced_warm(temps, ice)
    return {"source": "syke", "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "temps": temps, "ice": ice}
