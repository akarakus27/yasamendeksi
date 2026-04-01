{{
    config(
        materialized='view',
        description='TÜİK 2023 Türkiye 81 il nüfus ve alan verisi.'
    )
}}

with source as (
    select * from {{ source('raw', 'turkey_provinces') }}
)

select
    province_name,
    population,
    area_km2,
    pop_density,
    year
from source
where year = 2023
