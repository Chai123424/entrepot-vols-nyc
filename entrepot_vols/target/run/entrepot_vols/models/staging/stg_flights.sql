
  create view "entrepot"."dbt_staging"."stg_flights__dbt_tmp"
    
    
  as (
    select
    row_id::integer as flight_id,
    make_date(year::integer, month::integer, day::integer) as flight_date,
    carrier as carrier_code,
    flight::integer as flight_number,
    tailnum,
    origin as origin_airport,
    dest as dest_airport,
    dep_delay::numeric as departure_delay_min,
    arr_delay::numeric as arrival_delay_min,
    air_time::numeric as air_time_min,
    distance::numeric as distance_miles,
    (dep_time is null) as is_cancelled
from "entrepot"."dbt_raw"."flights"
  );