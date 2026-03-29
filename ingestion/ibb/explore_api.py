"""İBB CKAN API — dataset resource detaylarını gösterir."""
import requests

BASE = "https://data.ibb.gov.tr/api/3/action"

def show_resources(dataset_id: str, label: str):
    r = requests.get(f"{BASE}/package_show", params={"id": dataset_id}, timeout=15)
    data = r.json().get("result", {})
    print(f"\n=== {label} ===")
    print(f"Açıklama: {data.get('notes', '')[:200]}")
    for res in data.get("resources", []):
        print(f"  Format : {res.get('format')}")
        print(f"  Ad     : {res.get('name')}")
        print(f"  URL    : {res.get('url')}")
        print()

show_resources("6a5b3185-80f7-4d81-9e9e-afef4e894c64", "Traffic Density Map")
show_resources("1fddeb79-a456-485d-a17e-5ef7649e21ce", "Municipal Population")
show_resources("b3fbb6ce-03a5-4777-8c6c-111c73775523", "Istanbul Traffic Index")
