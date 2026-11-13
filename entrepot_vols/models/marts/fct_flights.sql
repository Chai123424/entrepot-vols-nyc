with flights as (
    select * from {{ ref('stg_flights') }}
),
dates as (
    select * from {{ ref('dim_date') }}
)

select
    f.flight_id,
    d.date_key,
    f.carrier_code,
    f.origin_airport as origin_airport_code,
    f.dest_airport as dest_airport_code,
    f.tailnum,
    f.departure_delay_min,
    f.arrival_delay_min,
    f.air_time_min,
    f.distance_miles,
    f.is_cancelled
from flights f
left join dates d on d.full_date = f.flight_date