{{
    config(
        materialized='view',
        description='İlçe bazlı trafik yoğunluk skoru. Daha az trafik = daha yüksek skor.'
    )
}}

with source as (
    select * from {{ source('raw', 'osm_traffic') }}
),

-- Bileşik trafik yükü: sinyal + geçit + ana yol (ağırlıklı)
weighted as (
    select
        district_name,
        city_name,
        traffic_signals,
        crossings,
        major_roads,
        -- Ana yol daha ağır, sinyal ve geçit daha hafif
        (traffic_signals * 1.0 + crossings * 1.5 + major_roads * 2.0) as traffic_load
    from source
),

normalized as (
    select
        district_name,
        city_name,
        traffic_signals,
        crossings,
        major_roads,
        traffic_load,
        -- Ters min-max: yüksek trafik yükü = düşük skor (0-100)
        round(
            (1.0 - (traffic_load - min(traffic_load) over())
            / nullif(max(traffic_load) over() - min(traffic_load) over(), 0))
            * 100.0,
        1) as traffic_score
    from weighted
)

select * from normalized
