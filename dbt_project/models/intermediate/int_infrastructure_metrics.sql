{{
    config(
        materialized='view',
        description='İlçe başına altyapı metrikleri: park, market, otobüs durağı yoğunluğu (0-100 normalize).'
    )
}}

with amenities as (
    select * from {{ ref('stg_osm__amenities') }}
),

pivoted as (
    select
        district_name,
        city_name,
        sum(case when amenity_type = 'park'        then count else 0 end) as park_count,
        sum(case when amenity_type = 'supermarket' then count else 0 end) as supermarket_count,
        sum(case when amenity_type = 'bus_stop'    then count else 0 end) as bus_stop_count
    from amenities
    group by district_name, city_name
),

normalized as (
    select
        district_name,
        city_name,
        park_count,
        supermarket_count,
        bus_stop_count,
        round(
            (park_count - min(park_count) over ()) * 100.0
            / nullif(max(park_count) over () - min(park_count) over (), 0), 1
        ) as park_score,
        round(
            (supermarket_count - min(supermarket_count) over ()) * 100.0
            / nullif(max(supermarket_count) over () - min(supermarket_count) over (), 0), 1
        ) as supermarket_score,
        round(
            (bus_stop_count - min(bus_stop_count) over ()) * 100.0
            / nullif(max(bus_stop_count) over () - min(bus_stop_count) over (), 0), 1
        ) as bus_stop_score
    from pivoted
),

final as (
    select
        district_name,
        city_name,
        park_count,
        supermarket_count,
        bus_stop_count,
        park_score,
        supermarket_score,
        bus_stop_score,
        -- Altyapı skoru: park %30, market %30, otobüs %40
        round(
            coalesce(park_score, 0) * 0.3
            + coalesce(supermarket_score, 0) * 0.3
            + coalesce(bus_stop_score, 0) * 0.4,
        1) as infrastructure_score
    from normalized
)

select * from final
