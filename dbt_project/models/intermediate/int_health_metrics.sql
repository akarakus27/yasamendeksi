{{
    config(
        materialized='view',
        description='İlçe başına sağlık erişim metrikleri: hastane ve eczane yoğunluğu (0-100 normalize).'
    )
}}

with amenities as (
    select * from {{ ref('stg_osm__amenities') }}
),

pivoted as (
    select
        district_name,
        city_name,
        sum(case when amenity_type = 'hospital'  then count else 0 end) as hospital_count,
        sum(case when amenity_type = 'pharmacy'  then count else 0 end) as pharmacy_count
    from amenities
    group by district_name, city_name
),

normalized as (
    select
        district_name,
        city_name,
        hospital_count,
        pharmacy_count,
        -- Min-max normalizasyon (0-100)
        round(
            case
                when max(hospital_count) over () = min(hospital_count) over () then 50
                else (hospital_count - min(hospital_count) over ()) * 100.0
                     / nullif(max(hospital_count) over () - min(hospital_count) over (), 0)
            end, 1
        ) as hospital_score,
        round(
            case
                when max(pharmacy_count) over () = min(pharmacy_count) over () then 50
                else (pharmacy_count - min(pharmacy_count) over ()) * 100.0
                     / nullif(max(pharmacy_count) over () - min(pharmacy_count) over (), 0)
            end, 1
        ) as pharmacy_score
    from pivoted
),

final as (
    select
        district_name,
        city_name,
        hospital_count,
        pharmacy_count,
        hospital_score,
        pharmacy_score,
        -- Sağlık boyutu skoru: hastane %60, eczane %40
        round(hospital_score * 0.6 + pharmacy_score * 0.4, 1) as health_score
    from normalized
)

select * from final
