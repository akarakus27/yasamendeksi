-- PostGIS uzantısını aktifleştir
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;

-- Schema'ları oluştur
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS intermediate;
CREATE SCHEMA IF NOT EXISTS analytics;

-- raw.districts: ilçe referans tablosu
CREATE TABLE IF NOT EXISTS raw.districts (
    id              SERIAL PRIMARY KEY,
    district_name   VARCHAR(100) NOT NULL,
    city_name       VARCHAR(100) NOT NULL,
    population      INTEGER,
    area_km2        NUMERIC(10, 2),
    geom            GEOMETRY(MULTIPOLYGON, 4326),
    created_at      TIMESTAMP DEFAULT NOW()
);

-- raw.osm_amenities: OSM'den çekilen ilçe bazlı tesis sayıları
CREATE TABLE IF NOT EXISTS raw.osm_amenities (
    id              SERIAL PRIMARY KEY,
    district_name   VARCHAR(100) NOT NULL,
    city_name       VARCHAR(100) NOT NULL DEFAULT 'İstanbul',
    amenity_type    VARCHAR(50) NOT NULL,  -- hospital, school, park, pharmacy, supermarket, bus_stop
    count           INTEGER NOT NULL DEFAULT 0,
    fetched_at      TIMESTAMP DEFAULT NOW()
);

-- raw.data_source_log: ingestion logları
CREATE TABLE IF NOT EXISTS raw.data_source_log (
    id              SERIAL PRIMARY KEY,
    source_name     VARCHAR(100) NOT NULL,
    table_name      VARCHAR(200) NOT NULL,
    rows_loaded     INTEGER,
    loaded_at       TIMESTAMP DEFAULT NOW(),
    status          VARCHAR(20) DEFAULT 'success',
    notes           TEXT
);
