select
    faa as airport_code,
    name as airport_name,
    nullif(lat::text, '')::double precision as latitude,
    nullif(lon::text, '')::double precision as longitude,
    tzone as timezone
from {{ ref('airports') }}