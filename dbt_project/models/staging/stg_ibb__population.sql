{{
    config(
        materialized='view',
        description='İBB/TÜİK nüfus verisini temizler. Nüfus yoğunluğu kalabalık göstergesi olarak kullanılır.'
    )
}}

with source as (
    select * from {{ source('raw', 'ibb_population') }}
),

latest as (
    -- En güncel yılı al
    select * from source
    where year = (select max(year) from source)
),

final as (
    select
        district_name,
        city_name,
        year,
        population,
        area_km2,
        pop_density
    from latest
)

select * from final
