with reference_airports as (
    select
        airport_code,
        airport_name,
        latitude,
        longitude,
        timezone
    from {{ ref('stg_airports') }}
),
complement_manuel (airport_code, airport_name, latitude, longitude, timezone) as (
    values
        ('SJU', 'Luis Muñoz Marín International Airport', null::double precision, null::double precision, 'America/Puerto_Rico'),
        ('BQN', 'Rafael Hernández Airport', null::double precision, null::double precision, 'America/Puerto_Rico'),
        ('STT', 'Cyril E. King Airport', null::double precision, null::double precision, 'America/St_Thomas'),
        ('PSE', 'Mercedita Airport', null::double precision, null::double precision, 'America/Puerto_Rico')
)
select
    airport_code,
    airport_name,
    latitude,
    longitude,
    timezone
from reference_airports
union all
select
    c.airport_code,
    c.airport_name,
    c.latitude,
    c.longitude,
    c.timezone
from complement_manuel c
left join reference_airports r on r.airport_code = c.airport_code
where r.airport_code is null
