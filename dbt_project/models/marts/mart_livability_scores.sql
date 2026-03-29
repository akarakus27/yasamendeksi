{{
    config(
        materialized='table',
        description='Ana çıktı tablosu: ilçe bazlı yaşanabilirlik skoru ve boyut skorları.'
    )
}}

with health as (
    select * from {{ ref('int_health_metrics') }}
),

education as (
    select * from {{ ref('int_education_metrics') }}
),

infrastructure as (
    select * from {{ ref('int_infrastructure_metrics') }}
),

crowding as (
    select * from {{ ref('int_crowding_metrics') }}
),

joined as (
    select
        h.district_name,
        h.city_name,
        -- Ham sayılar
        h.hospital_count,
        h.pharmacy_count,
        e.school_count,
        i.park_count,
        i.supermarket_count,
        i.bus_stop_count,
        c.population,
        c.area_km2,
        c.pop_density,
        -- Boyut skorları (0-100)
        h.health_score,
        e.education_score,
        i.infrastructure_score,
        c.crowding_score,
        -- Toplam skor: sağlık %30, eğitim %25, altyapı %25, kalabalık %20
        -- crowding_score NULL ise diğer 3 boyutun ortalamasını al
        round(
            case
                when c.crowding_score is not null then
                    h.health_score        * 0.30
                    + e.education_score   * 0.25
                    + i.infrastructure_score * 0.25
                    + c.crowding_score    * 0.20
                else
                    (h.health_score + e.education_score + i.infrastructure_score) / 3.0
            end,
        1) as livability_score,
        current_timestamp as calculated_at
    from health h
    left join education    e using (district_name, city_name)
    left join infrastructure i using (district_name, city_name)
    left join crowding      c on h.district_name = c.district_name
)

select * from joined
order by livability_score desc
