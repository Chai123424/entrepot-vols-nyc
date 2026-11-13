select
    airport_code,
    airport_name,
    latitude,
    longitude,
    timezone
from {{ ref('stg_airports') }}