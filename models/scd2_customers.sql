with versions as (
  select
    *,
    row_number() over (
      partition by customer_id, updated_at
      order by _loaded_at desc
    ) as rn
  from {{ source('landing', 'landing_customers') }}
)

select
  customer_id,
  first_name,
  last_name,
  email,
  city,
  case city
    when 'Wroclaw' then 'WRO'
    when 'Warszawa' then 'WAW'
    when 'Krakow' then 'KRK'
  end as branch_id,
  updated_at as valid_from,
  lead(updated_at) over (partition by customer_id order by updated_at) as valid_to,
  lead(updated_at) over (partition by customer_id order by updated_at) is null as is_current,
  row_number() over (partition by customer_id order by updated_at) as version_no
from versions
where rn = 1
