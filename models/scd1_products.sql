select * except (rn)
from (
  select
    *,
    row_number() over (
      partition by product_id
      order by updated_at desc, _loaded_at desc
    ) as rn
  from {{ source('landing', 'landing_products') }}
)
where rn = 1
