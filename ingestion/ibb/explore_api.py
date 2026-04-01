"""İBB CKAN API — dataset resource detaylarını gösterir."""
import requests

BASE = "https://data.ibb.gov.tr/api/3/action"

def show_resources(dataset_id: str, label: str):
    r = requests.get(f"{BASE}/package_show", params={"id": dataset_id}, timeout=15)
    data = r.json().get("result", {})
    print(f"\n=== {label} ===")
    for res in data.get("resources", []):
        print(f"  Format : {res.get('format')}")
        print(f"  Ad     : {res.get('name')}")
        print(f"  URL    : {res.get('url')}")
        print()

show_resources("0c3c3369-9ad6-47af-ad9b-3761e20bc86f", "Park & Yeşil Alan")
show_resources("602bd2c7-8480-404d-b52d-41d0dd906b7b", "Hava Kalitesi Ölçüm")
show_resources("a86fd366-e913-4940-b168-4cccb48603fc", "34 Dakika Kültür İndeksi")
show_resources("16ef084a-185a-401d-bd63-5e8e916c720c", "Spor İlçe Bazlı")
show_resources("2afda6c7-e8a6-4945-ade6-0be094797fbc", "Kütüphane Lokasyon")
show_resources("408fb794-90e8-4672-94d1-54b9e1510c10", "Müze Lokasyon")
