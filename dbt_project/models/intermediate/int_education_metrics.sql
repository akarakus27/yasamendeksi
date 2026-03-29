{{
    config(
        materialized='view',
        description='İlçe başına eğitim metrikleri: okul yoğunluğu (0-100 normalize).'
    )
}}

with amenities as (
    select * from {{ ref('stg_osm__amenities') }}
),

pivoted as (
    select
        district_name,
        city_name,
        sum(case when amenity_type = 'school' then count else 0 end) as school_count
    from amenities
    group by district_name, city_name
),

normalized as (
    select
        district_name,
        city_name,
        school_count,
        round(
            case
                when max(school_count) over () = min(school_count) over () then 50
                else (school_count - min(school_count) over ()) * 100.0
                     / nullif(max(school_count) over () - min(school_count) over (), 0)
            end, 1
        ) as education_score
    from pivoted
)

select * from normalized
