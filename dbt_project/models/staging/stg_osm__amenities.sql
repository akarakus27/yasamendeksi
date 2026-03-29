{{
    config(
        materialized='view',
        description='OSM ham verisini temizler ve standardize eder.'
    )
}}

with source as (
    select * from {{ source('raw', 'osm_amenities') }}
),

cleaned as (
    select
        id,
        trim(district_name)                         as district_name,
        trim(city_name)                             as city_name,
        lower(trim(amenity_type))                   as amenity_type,
        greatest(count, 0)                          as count,  -- negatif değer olmasın
        fetched_at::date                            as fetched_date
    from source
    -- En son çekilen tarihin verisini al
    where fetched_at::date = (select max(fetched_at::date) from {{ source('raw', 'osm_amenities') }})
)

select * from cleaned
