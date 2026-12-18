"""One-off dev tool: build app/static/ua_cities.json (city autocomplete list).

Source: the official KATOTTG codifier of Ukraine (Кодифікатор
адміністративно-територіальних одиниць), as a JSON snapshot from
https://github.com/0G3RA/ua-geo-set (data/raw-kattog.json, MIT license).
Takes every city (category "M") plus Kyiv and Sevastopol (category "K",
cities with special status). English names come from the app's own
transliteration (official national table, Resolution No. 55/2010), e.g.
Київ -> Kyiv, Запоріжжя -> Zaporizhzhia.

Usage, from the project root:
    python scripts/build_city_list.py path/to/raw-kattog.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.services.transliteration import transliterate  # noqa: E402

TARGET = ROOT / "app" / "static" / "ua_cities.json"


def main(source: Path) -> None:
    data = json.loads(source.read_text(encoding="utf-8"))
    items = data["items"]
    regions = {i["level1"]: i["name"] for i in items if i["category"] in ("O", "K")}

    cities = []
    for item in items:
        if item["category"] not in ("M", "K"):
            continue
        name = item["name"].strip()
        region = regions.get(item["level1"], "")
        if item["category"] == "K":
            region = ""  # Kyiv / Sevastopol are regions of their own
        elif region != "Автономна Республіка Крим":
            region = f"{region} обл."
        cities.append({"uk": name, "en": transliterate(name), "region": region})

    cities.sort(key=lambda c: (c["uk"].lower(), c["region"]))
    TARGET.write_text(
        json.dumps({"source": f"KATOTTG {data.get('orderDate', '')}", "cities": cities}, ensure_ascii=False, separators=(",", ":"))
        + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(cities)} cities to {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
