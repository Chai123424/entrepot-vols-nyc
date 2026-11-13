
  create view "entrepot"."dbt_staging"."stg_airlines__dbt_tmp"
    
    
  as (
    select
    carrier as carrier_code,
    name as airline_name
from "entrepot"."dbt_raw"."airlines"
  );