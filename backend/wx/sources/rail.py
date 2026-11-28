"""Fintraffic Digitraffic Rail (CC BY 4.0): passenger trains running now, with position and delay,
from the GraphQL API (one small query instead of the full timetable)."""

from datetime import datetime, timezone

from .. import net
from ..store import iso

GRAPHQL = "https://rata.digitraffic.fi/api/v2/graphql/graphql"
HEADERS = {"Digitraffic-User": "wx.fi"}

QUERY = """{ currentlyRunningTrains(where: {or: [
  {trainType: {trainCategory: {name: {equals: "Long-distance"}}}},
  {trainType: {trainCategory: {name: {equals: "Commuter"}}}}]}) {
  trainNumber departureDate commuterLineid
  trainType { name trainCategory { name } }
  trainLocations(orderBy: {timestamp: DESCENDING}, take: 1) { speed location timestamp }
  origin: timeTableRows(where: {type: {equals: "DEPARTURE"}}, orderBy: {scheduledTime: ASCENDING}, take: 1) { station { name } }
  dest: timeTableRows(where: {type: {equals: "ARRIVAL"}}, orderBy: {scheduledTime: DESCENDING}, take: 1) { scheduledTime station { name } }
  last: timeTableRows(where: {actualTime: {unequals: null}}, orderBy: {scheduledTime: DESCENDING}, take: 1) {
    differenceInMinutes station { name } causes { categoryCode { name } } }
} }"""


def _station(rows: list[dict]) -> str | None:
    if not rows:
        return None
    n = ((rows[0].get("station") or {}).get("name") or "").strip()
    return n.removesuffix(" asema") or None


def summarize(data: dict) -> list[dict]:
    out = []
    for t in data.get("currentlyRunningTrains") or []:
        loc = (t.get("trainLocations") or [None])[0]
        last = (t.get("last") or [None])[0] or {}
        cat = ((t.get("trainType") or {}).get("trainCategory") or {}).get("name")
        causes = [((c.get("categoryCode") or {}).get("name")) for c in last.get("causes") or []]
        out.append(
            {
                "num": t["trainNumber"],
                "type": (t.get("trainType") or {}).get("name"),
                "line": t.get("commuterLineid") or None,
                "commuter": cat == "Commuter",
                "lat": None if not loc else round(loc["location"][1], 4),
                "lon": None if not loc else round(loc["location"][0], 4),
                "speed": None if not loc else loc.get("speed"),
                "from": _station(t.get("origin") or []),
                "to": _station(t.get("dest") or []),
                "toTime": ((t.get("dest") or [{}])[0] or {}).get("scheduledTime"),
                "delay": last.get("differenceInMinutes"),
                "at": _station([last]) if last else None,
                "cause": next((c for c in causes if c), None),
            }
        )
    out.sort(key=lambda x: -(x["delay"] or 0))
    return out


def running_trains() -> dict:
    r = net.client().post(GRAPHQL, json={"query": QUERY}, headers=HEADERS, timeout=30)
    r.raise_for_status()
    d = r.json()
    if d.get("errors"):
        raise RuntimeError(f"graphql: {d['errors'][0].get('message', '')[:200]}")
    return {"source": "digitraffic", "updated": iso(datetime.now(timezone.utc)), "trains": summarize(d["data"])}
