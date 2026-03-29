{{
    config(
        materialized='view',
        description='Nüfus yoğunluğundan kalabalık skoru üretir. Yüksek yoğunluk = düşük skor (ters normalizasyon).'
    )
}}

with pop as (
    select * from {{ ref('stg_ibb__population') }}
),

normalized as (
    select
        district_name,
        city_name,
        population,
        area_km2,
        pop_density,
        -- Ters normalizasyon: yoğunluk yüksek → skor düşük
        round(
            100 - (
                (pop_density - min(pop_density) over ()) * 100.0
                / nullif(max(pop_density) over () - min(pop_density) over (), 0)
            ), 1
        ) as crowding_score
    from pop
)

select * from normalized
