{{
    config(
        materialized='view',
        description='OSM il bazlı tesis sayıları — İstanbul hariç 80 il.'
    )
}}

with source as (
    select * from {{ source('raw', 'osm_province_amenities') }}
),

cleaned as (
    select
        trim(province_name)         as province_name,
        lower(trim(amenity_type))   as amenity_type,
        greatest(count, 0)          as count,
        fetched_at::date            as fetched_date
    from source
    where fetched_at::date = (select max(fetched_at::date) from source)
)

select * from cleaned
