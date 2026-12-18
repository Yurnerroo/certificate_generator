"""The city autocomplete list (app/static/ua_cities.json) is served and has
the official cities with correct English names."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def _cities() -> list[dict]:
    resp = TestClient(app).get("/static/ua_cities.json")
    assert resp.status_code == 200
    return resp.json()["cities"]


def test_city_list_is_complete():
    # 459 cities + Kyiv and Sevastopol (special status) in KATOTTG
    assert len(_cities()) == 461


def test_known_cities_and_english_names():
    by_name = {c["uk"]: c for c in _cities()}
    assert by_name["Рівне"]["en"] == "Rivne"
    assert by_name["Київ"]["en"] == "Kyiv"
    assert by_name["Запоріжжя"]["en"] == "Zaporizhzhia"
    assert by_name["Івано-Франківськ"]["en"] == "Ivano-Frankivsk"
    assert by_name["Рівне"]["region"] == "Рівненська обл."
