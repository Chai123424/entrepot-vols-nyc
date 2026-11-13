select
    tailnum,
    year::integer as manufacture_year,
    manufacturer,
    model,
    seats::integer as seats
from {{ ref('planes') }}