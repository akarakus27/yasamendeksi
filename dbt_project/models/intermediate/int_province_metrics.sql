{{
    config(
        materialized='view',
        description='80 il için tesis ve nüfus yoğunluğu metrikleri, normalize edilmiş skorlar.'
    )
}}

with amenities as (
    select * from {{ ref('stg_osm__province_amenities') }}
),

pop as (
    select * from {{ ref('stg_turkey__provinces') }}
),

pivoted as (
    select
        province_name,
        sum(case when amenity_type = 'hospital'    then count else 0 end) as hospital_count,
        sum(case when amenity_type = 'school'      then count else 0 end) as school_count,
        sum(case when amenity_type = 'park'        then count else 0 end) as park_count,
        sum(case when amenity_type = 'pharmacy'    then count else 0 end) as pharmacy_count,
        sum(case when amenity_type = 'supermarket' then count else 0 end) as supermarket_count,
        sum(case when amenity_type = 'bus_stop'    then count else 0 end) as bus_stop_count
    from amenities
    group by province_name
),

joined as (
    select
        p.province_name,
        p.population,
        p.area_km2,
        p.pop_density,
        coalesce(a.hospital_count,    0) as hospital_count,
        coalesce(a.school_count,      0) as school_count,
        coalesce(a.park_count,        0) as park_count,
        coalesce(a.pharmacy_count,    0) as pharmacy_count,
        coalesce(a.supermarket_count, 0) as supermarket_count,
        coalesce(a.bus_stop_count,    0) as bus_stop_count,
        -- Kişi başına normalize
        round(coalesce(a.hospital_count,    0) * 100000.0 / nullif(p.population, 0), 2) as hospitals_per_100k,
        round(coalesce(a.school_count,      0) * 100000.0 / nullif(p.population, 0), 2) as schools_per_100k,
        round(coalesce(a.pharmacy_count,    0) * 100000.0 / nullif(p.population, 0), 2) as pharmacies_per_100k
    from pop p
    left join pivoted a using (province_name)
),

scored as (
    select
        *,
        -- Sağlık skoru
        round(
            (hospitals_per_100k - min(hospitals_per_100k) over()) * 100.0
            / nullif(max(hospitals_per_100k) over() - min(hospitals_per_100k) over(), 0)
            * 0.6
            +
            (pharmacies_per_100k - min(pharmacies_per_100k) over()) * 100.0
            / nullif(max(pharmacies_per_100k) over() - min(pharmacies_per_100k) over(), 0)
            * 0.4,
        1) as health_score,
        -- Eğitim skoru
        round(
            (schools_per_100k - min(schools_per_100k) over()) * 100.0
            / nullif(max(schools_per_100k) over() - min(schools_per_100k) over(), 0),
        1) as education_score,
        -- Altyapı skoru
        round(
            (bus_stop_count - min(bus_stop_count) over()) * 100.0
            / nullif(max(bus_stop_count) over() - min(bus_stop_count) over(), 0) * 0.4
            +
            (supermarket_count - min(supermarket_count) over()) * 100.0
            / nullif(max(supermarket_count) over() - min(supermarket_count) over(), 0) * 0.3
            +
            (park_count - min(park_count) over()) * 100.0
            / nullif(max(park_count) over() - min(park_count) over(), 0) * 0.3,
        1) as infrastructure_score,
        -- Kalabalık skoru (ters)
        round(
            100 - (pop_density - min(pop_density) over()) * 100.0
            / nullif(max(pop_density) over() - min(pop_density) over(), 0),
        1) as crowding_score
    from joined
)

select * from scored
