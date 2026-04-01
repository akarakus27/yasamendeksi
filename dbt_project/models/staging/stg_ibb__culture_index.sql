{{
    config(
        materialized='view',
        description='İBB 34 Dakika İstanbul kültürel aktivite indeksi — ilçe ortalaması.'
    )
}}

with source as (
    select * from {{ source('raw', 'ibb_culture_index') }}
),

normalized as (
    select
        district_name,
        city_name,
        culture_index,
        mahalle_count,
        -- Min-max normalizasyon (0-100)
        round(
            (culture_index - min(culture_index) over()) * 100.0
            / nullif(max(culture_index) over() - min(culture_index) over(), 0),
        1) as culture_score
    from source
)

select * from normalized
