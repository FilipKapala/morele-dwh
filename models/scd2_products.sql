with versions as (
  select
    *,
    row_number() over (
      partition by product_id, updated_at
      order by _loaded_at desc
    ) as rn
  from {{ source('landing', 'landing_products') }}
)

select
  product_id,
  product_name,
  price,
  category_id,
  updated_at as valid_from,
  lead(updated_at) over (partition by product_id order by updated_at) as valid_to,
  lead(updated_at) over (partition by product_id order by updated_at) is null as is_current,
  row_number() over (partition by product_id order by updated_at) as version_no
from versions
where rn = 1
