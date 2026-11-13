select
    carrier as carrier_code,
    name as airline_name
from {{ ref('airlines') }}