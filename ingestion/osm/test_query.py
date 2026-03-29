"""Adalar ilçesi için admin_level test scripti."""
import requests

MIRROR = "https://overpass.kumi.systems/api/interpreter"

# Önce Adalar'ın admin_level'ini bulalım
query = """
[out:json][timeout:30];
relation["name"="Adalar"]["boundary"="administrative"]["admin_level"];
out tags;
"""

response = requests.post(MIRROR, data={"data": query}, timeout=35)
data = response.json()
for el in data.get("elements", []):
    print(el.get("tags", {}).get("admin_level"), el.get("tags", {}).get("name"))
