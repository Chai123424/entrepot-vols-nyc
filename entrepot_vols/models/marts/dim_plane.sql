select
    tailnum,
    manufacture_year,
    manufacturer,
    model,
    seats,
    (2013 - manufacture_year) as plane_age_years
from {{ ref('stg_planes') }}