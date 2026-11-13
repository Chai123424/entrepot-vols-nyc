
  create view "entrepot"."dbt_staging"."stg_planes__dbt_tmp"
    
    
  as (
    select
    tailnum,
    year::integer as manufacture_year,
    manufacturer,
    model,
    seats::integer as seats
from "entrepot"."dbt_raw"."planes"
  );