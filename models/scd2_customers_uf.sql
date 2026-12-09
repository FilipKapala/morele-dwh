select
  *,
  valid_from as active_from,
  coalesce(valid_to, timestamp '9999-12-31 23:59:59') as active_to,
  if(is_current, 'TAK', 'NIE') as current_flag
from {{ ref('scd2_customers') }}
