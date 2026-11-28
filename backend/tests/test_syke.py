from wx.sources import syke

META = {
    1: {"name": "Kilpisjärvi", "lake": "Kilpisjärvi", "mun": "Enontekiö", "lat": 69.0492, "lon": 20.7936},
    2: {"name": "Pielisjoki, Joensuu", "lake": None, "mun": "Joensuu", "lat": 62.5983, "lon": 29.7706},
}


def test_dms():
    assert syke.dms("623554") == round(62 + 35 / 60 + 54 / 3600, 4)
    assert syke.dms("") is None and syke.dms("62x") is None


def test_temps_latest_per_site_and_string_values():
    rows = [
        {"Paikka_Id": 2, "Aika": "2026-11-26T00:00:00", "Arvo": "2.1"},
        {"Paikka_Id": 2, "Aika": "2026-11-27T00:00:00", "Arvo": "0.7"},
        {"Paikka_Id": 99, "Aika": "2026-11-27T00:00:00", "Arvo": "5"},  # unknown site
    ]
    t = syke.summarize_temps(rows, META)
    assert [(x["name"], x["t"], x["date"]) for x in t] == [("Pielisjoki, Joensuu", 0.7, "2026-11-27")]


def test_ice_latest_day_flags():
    rows = [
        {"Paikka_Id": 1, "Aika": "2026-11-16T00:00:00", "Arvo": 5, "Lippu_Id": 41},
        {"Paikka_Id": 1, "Aika": "2026-11-23T00:00:00", "Arvo": 3, "Lippu_Id": 37},
        {"Paikka_Id": 1, "Aika": "2026-11-23T00:00:00", "Arvo": 11, "Lippu_Id": 41},
        {"Paikka_Id": 1, "Aika": "2026-11-23T00:00:00", "Arvo": 11, "Lippu_Id": 113},
        {"Paikka_Id": 2, "Aika": "2026-11-20T00:00:00", "Arvo": 0, "Lippu_Id": 43},
    ]
    ice = {x["id"]: x for x in syke.summarize_ice(rows, META)}
    assert (ice[1]["ice"], ice[1]["clear"], ice[1]["snow"], ice[1]["weak"], ice[1]["date"]) == (11, 11, 3, False, "2026-11-23")
    assert ice[2]["weak"] is True and ice[2]["ice"] is None


def test_drop_warm_reading_next_to_ice():
    temps = [{**META[1], "t": 15.2}, {**META[2], "t": 0.7}]
    ice = [{**META[1], "ice": 11}]
    assert [t["name"] for t in syke.drop_iced_warm(temps, ice)] == ["Pielisjoki, Joensuu"]
