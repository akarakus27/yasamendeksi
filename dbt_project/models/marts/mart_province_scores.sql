{{
    config(
        materialized='table',
        description='Türkiye 81 il yaşanabilirlik skoru. İstanbul için ilçe ortalaması kullanılır.'
    )
}}

with province_metrics as (
    -- İstanbul hariç 80 il
    select * from {{ ref('int_province_metrics') }}
    where province_name != 'İstanbul'
),

istanbul_agg as (
    select
        'İstanbul'                          as province_name,
        sum(population)                     as population,
        null::numeric                       as area_km2,
        null::numeric                       as pop_density,
        sum(hospital_count)                 as hospital_count,
        sum(school_count)                   as school_count,
        sum(park_count)                     as park_count,
        sum(pharmacy_count)                 as pharmacy_count,
        sum(supermarket_count)              as supermarket_count,
        sum(bus_stop_count)                 as bus_stop_count,
        null::numeric                       as hospitals_per_100k,
        null::numeric                       as schools_per_100k,
        null::numeric                       as pharmacies_per_100k,
        avg(health_score)                   as health_score,
        avg(education_score)                as education_score,
        avg(infrastructure_score)           as infrastructure_score,
        avg(crowding_score)                 as crowding_score,
        avg(traffic_score)                  as traffic_score
    from {{ ref('mart_livability_scores') }}
),

combined as (
    select
        province_name, population, area_km2, pop_density,
        hospital_count, school_count, park_count, pharmacy_count,
        supermarket_count, bus_stop_count,
        hospitals_per_100k, schools_per_100k, pharmacies_per_100k,
        health_score, education_score, infrastructure_score, crowding_score,
        null::numeric as traffic_score
    from province_metrics
    union all
    select * from istanbul_agg
),

final as (
    select
        province_name,
        population,
        area_km2,
        pop_density,
        hospital_count,
        school_count,
        park_count,
        pharmacy_count,
        supermarket_count,
        bus_stop_count,
        health_score,
        education_score,
        infrastructure_score,
        crowding_score,
        traffic_score,
        round(
            coalesce(health_score, 0)           * 0.28
            + coalesce(education_score, 0)      * 0.23
            + coalesce(infrastructure_score, 0) * 0.23
            + coalesce(crowding_score, 0)       * 0.18
            + coalesce(traffic_score, 50)       * 0.08,
        1) as livability_score,
        current_timestamp as calculated_at
    from combined
)

select * from final
order by livability_score desc nulls last
