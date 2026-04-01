"""
Türkiye il sınırlarını hazır GeoJSON kaynağından indirir.
Çıktı: dashboard/data/turkey_provinces.geojson

Kullanım:
    python ingestion/utils/fetch_geojson.py
"""
import json
import logging
import requests
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

OUTPUT_PATH = Path(__file__).parent.parent.parent / "dashboard" / "data" / "turkey_provinces.geojson"

# Türkiye il sınırları — GitHub'da açık kaynak GeoJSON
SOURCES = [
    "https://raw.githubusercontent.com/cihadturhan/tr-geojson/master/geo/tr-cities-utf8.json",
    "https://raw.githubusercontent.com/alpers/Turkey-Maps-GeoJSON/master/tr-cities.json",
]


def fetch_geojson() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    for url in SOURCES:
        try:
            logger.info(f"Deneniyor: {url}")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()

            # Feature sayısını kontrol et
            features = data.get("features", [])
            if len(features) < 50:
                logger.warning(f"Az feature ({len(features)}), sonraki kaynak deneniyor...")
                continue

            # province_name alanını standartlaştır
            for f in features:
                props = f.get("properties", {})
                # Farklı kaynaklarda farklı alan adları olabilir
                name = (
                    props.get("name")
                    or props.get("NAME_1")
                    or props.get("il_adi")
                    or props.get("province")
                    or ""
                )
                f["properties"]["province_name"] = name

            with open(OUTPUT_PATH, "w", encoding="utf-8") as out:
                json.dump(data, out, ensure_ascii=False)

            logger.info(f"✓ {len(features)} il sınırı kaydedildi → {OUTPUT_PATH}")
            return

        except Exception as e:
            logger.error(f"Hata: {url} — {e}")
            continue

    logger.error("Tüm kaynaklar başarısız oldu.")


if __name__ == "__main__":
    fetch_geojson()
