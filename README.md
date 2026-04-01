# Türkiye İlçe Bazlı Yaşanabilirlik Endeksi

Türkiye'deki ilçeleri **eğitim, sağlık, ulaşım, hava kalitesi, güvenlik ve ekonomi** boyutlarında puanlayan, interaktif harita tabanlı bir analitik platform.

---

## Proje Amacı

Bir şehirde veya ilçede yaşamanın "ne kadar iyi" olduğunu tek bir sayıyla ifade etmek zordur. Bu proje, farklı yaşam kalitesi göstergelerini açık verilerle bir araya getirerek ilçe düzeyinde karşılaştırılabilir bir **yaşanabilirlik skoru** üretir.

Amaçlar:
- Vatandaşların taşınma veya yatırım kararlarında veri odaklı bir perspektif sunmak
- Politika yapıcıların hizmet dağılımındaki eşitsizlikleri görmesini kolaylaştırmak
- Açık verinin gücünü somut bir ürüne dönüştürmek

---

## Mimari

```
Açık Veri Kaynakları
(İBB, OSM, OpenAQ, Open-Meteo)
         │
         ▼
   Python Ingestion
         │
         ▼
  PostgreSQL + PostGIS   ←── Docker ile ayağa kalkar
  (raw / staging / intermediate / analytics)
         │
         ▼
      dbt-core            ←── veri dönüşümleri ve modeller
         │
         ▼
     Streamlit            ←── interaktif harita & grafikler
```

---

## Veri Kaynakları

| Kaynak | Kapsam |
|---|---|
| İBB Açık Veri (CKAN API) | İstanbul ilçe verileri |
| OpenStreetMap Overpass | Hastane, okul, ulaşım noktaları |
| OpenAQ v3 | Hava kalitesi ölçümleri |
| Open-Meteo | İklim ve hava durumu |
| TÜİK *(Faz 2)* | Demografik ve ekonomik göstergeler |
| AFAD / Kandilli *(Faz 2)* | Deprem risk verileri |

---

## Hızlı Başlangıç

### Gereksinimler
- Docker & Docker Compose
- Python 3.11+

### Kurulum

```bash
# 1. Repoyu klonla
git clone <repo-url>
cd yaşamendeksi

# 2. Veritabanını başlat
docker-compose up -d

# 3. Python bağımlılıklarını kur
pip install -r requirements.txt

# 4. Veriyi çek
python ingestion/osm/run.py
python ingestion/openaq/run.py
python ingestion/open_meteo/run.py

# 5. dbt modellerini çalıştır
cd dbt_project
dbt run

# 6. Dashboard'u başlat
streamlit run dashboard/app.py
```

---

## Klasör Yapısı

```
yaşamendeksi/
├── ingestion/          # Veri çekme scriptleri (OSM, OpenAQ, Open-Meteo, İBB)
├── dbt_project/        # dbt modelleri (staging → intermediate → marts)
│   └── models/
│       ├── staging/
│       ├── intermediate/
│       └── marts/
├── dashboard/          # Streamlit uygulaması
│   ├── app.py
│   ├── db.py
│   └── views/
├── api/                # FastAPI (Faz 3)
├── tests/
├── docker-compose.yml
└── requirements.txt
```

---

## Skorlama Metodolojisi

Her ilçe, aşağıdaki boyutlarda 0–100 arası puanlanır ve ağırlıklı ortalama alınarak genel skor hesaplanır:

| Boyut | Göstergeler |
|---|---|
| Sağlık | Hastane erişimi, eczane yoğunluğu |
| Eğitim | Okul erişimi, kapasite oranları |
| Ulaşım | Toplu taşıma durağı yoğunluğu |
| Hava Kalitesi | PM2.5, NO2 ölçüm ortalamaları |
| Yeşil Alan | Park ve orman erişimi |
| Güvenlik / Deprem | Deprem risk zonu *(Faz 2)* |

---

## İleride Eklenebilecekler

- **Faz 2 — Veri Zenginleştirme**
  - TÜİK nüfus ve gelir verileriyle ekonomik boyut
  - AFAD/Kandilli deprem risk katmanı
  - Tüm Türkiye ilçelerine genişleme (şu an İstanbul odaklı)

- **Faz 3 — API & Entegrasyon**
  - FastAPI ile REST endpoint'leri (ilçe bazlı skor sorgulama)
  - Mobil uyumlu harita embed desteği
  - Kullanıcı tanımlı ağırlıklarla kişiselleştirilmiş skor

- **Faz 4 — ML & Tahmin**
  - Geçmiş veriyle gelecek yaşanabilirlik tahmini
  - Anomali tespiti (ani kötüleşen ilçeler için uyarı)
  - İlçe kümeleme (benzer profilli ilçeleri grupla)

- **Genel İyileştirmeler**
  - Zaman serisi görünümü (yıllık değişim takibi)
  - PDF rapor çıktısı
  - Çoklu dil desteği (EN/TR)

---

## Katkıda Bulunma

Pull request'ler ve issue'lar açıktır. Veri kaynağı önerileri veya metodoloji tartışmaları için issue açabilirsiniz.

---

## Lisans

MIT
