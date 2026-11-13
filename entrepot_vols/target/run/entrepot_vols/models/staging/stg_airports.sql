
  create view "entrepot"."dbt_staging"."stg_airports__dbt_tmp"
    
    
  as (
    select
    faa as airport_code,
    name as airport_name,
    lat as latitude,
    lon as longitude,
    tzone as timezone
from "entrepot"."dbt_raw"."airports"
  );