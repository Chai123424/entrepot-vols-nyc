
  
    

  create  table "entrepot"."dbt_marts"."dim_date__dbt_tmp"
  
  
    as
  
  (
    with dates as (
    select generate_series(
        (select min(flight_date) from "entrepot"."dbt_staging"."stg_flights"),
        (select max(flight_date) from "entrepot"."dbt_staging"."stg_flights"),
        interval '1 day'
    )::date as full_date
)

select
    to_char(full_date, 'YYYYMMDD')::integer as date_key,
    full_date,
    extract(year from full_date)::integer as year,
    extract(month from full_date)::integer as month,
    trim(to_char(full_date, 'Month')) as month_name,
    extract(quarter from full_date)::integer as quarter,
    extract(day from full_date)::integer as day,
    extract(isodow from full_date)::integer as day_of_week,
    trim(to_char(full_date, 'Day')) as day_name,
    (extract(isodow from full_date) in (6, 7)) as is_weekend
from dates
  );
  