select
  * except (rn),
  case city
    when 'Wroclaw' then 'WRO'
    when 'Warszawa' then 'WAW'
    when 'Krakow' then 'KRK'
  end as branch_id
from (
  select
    *,
    row_number() over (
      partition by customer_id
      order by updated_at desc, _loaded_at desc
    ) as rn
  from {{ source('landing', 'landing_customers') }}
)
where rn = 1
