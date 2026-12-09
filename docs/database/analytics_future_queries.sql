-- Statements for the phase 2–4 data contracts in schema.md.
-- Execute after the relevant tables have been migrated. Bound periods are UTC [start, end).
-- Monetary means are returned as exact numerator/denominator pairs. Divide with Decimal.

-- name: revenue
SELECT currency,
       SUM(amount) AS total_minor,
       SUM(CASE WHEN revenue_type = 'affiliate' THEN amount ELSE 0 END) AS affiliate_minor,
       SUM(CASE WHEN revenue_type = 'seller_commission' THEN amount ELSE 0 END) AS seller_commission_minor,
       SUM(CASE WHEN revenue_type = 'advertising' THEN amount ELSE 0 END) AS advertising_minor,
       SUM(CASE WHEN revenue_type = 'promotion' THEN amount ELSE 0 END) AS promotion_minor,
       SUM(CASE WHEN revenue_type = 'tokens' THEN amount ELSE 0 END) AS tokens_minor
FROM revenue_transactions
WHERE status = 'recognized' AND recognized_at >= :period_start AND recognized_at < :period_end
GROUP BY currency;

-- name: advertising
SELECT currency, COUNT(*) AS cpm_impressions, SUM(cpm) AS revenue_thousandths_of_minor_unit
FROM advertising_impressions
WHERE billing_type = 'cpm' AND cpm IS NOT NULL
  AND occurred_at >= :period_start AND occurred_at < :period_end
GROUP BY currency;

-- name: paid_averages
-- Promotion average per seller and token ARPPU. Each total equals payers times its mean.
SELECT revenue_type, currency, SUM(amount) AS recognized_minor,
       NULLIF(CASE WHEN revenue_type = 'promotion' THEN COUNT(DISTINCT seller_id)
                   ELSE COUNT(DISTINCT user_id) END, 0) AS payers
FROM revenue_transactions
WHERE status = 'recognized' AND revenue_type IN ('promotion', 'tokens')
  AND recognized_at >= :period_start AND recognized_at < :period_end
GROUP BY revenue_type, currency;

-- name: arpu
SELECT currency, SUM(amount) AS recognized_minor,
       NULLIF((SELECT COUNT(DISTINCT s.user_id) FROM user_sessions AS s
               WHERE s.started_at >= :period_start AND s.started_at < :period_end), 0) AS active_users
FROM revenue_transactions
WHERE status = 'recognized' AND recognized_at >= :period_start AND recognized_at < :period_end
GROUP BY currency;

-- name: seller_take_rate
-- GMV is paid orders net of cancellations/refunds per the order accounting contract.
SELECT currency, SUM(total_amount) AS gmv_minor, SUM(commission_amount) AS commission_minor,
       100.0 * SUM(commission_amount) / NULLIF(SUM(total_amount), 0) AS take_rate_pct
FROM orders
WHERE status IN ('paid', 'fulfilled', 'delivered')
  AND paid_at >= :period_start AND paid_at < :period_end
GROUP BY currency;

-- name: token_conversion
WITH active AS (
    SELECT DISTINCT user_id FROM user_sessions
    WHERE user_id IS NOT NULL AND started_at >= :period_start AND started_at < :period_end
), buyers AS (
    SELECT DISTINCT a.user_id FROM active AS a
    JOIN payments AS p ON a.user_id = p.user_id
    WHERE p.payment_type = 'tokens' AND p.status = 'paid'
      AND p.paid_at >= :period_start AND p.paid_at < :period_end
)
SELECT COUNT(*) AS active_users, (SELECT COUNT(*) FROM buyers) AS buyers,
       100.0 * (SELECT COUNT(*) FROM buyers) / NULLIF(COUNT(*), 0) AS conversion_pct
FROM active;

-- name: generation_frequency
SELECT billing_type, COUNT(*) AS successful_generations
FROM ai_generation_logs
WHERE status = 'succeeded' AND billing_type IN ('free', 'paid')
  AND created_at >= :period_start AND created_at < :period_end
GROUP BY billing_type;

-- name: generation_cost
SELECT cost_currency, SUM(estimated_cost) AS total_microunits,
       COUNT(*) AS attempts, COUNT(estimated_cost) AS measured_attempts,
       CASE WHEN COUNT(estimated_cost) = COUNT(*) THEN COUNT(estimated_cost) END AS mean_denominator
FROM ai_generation_logs
WHERE created_at >= :period_start AND created_at < :period_end AND cost_currency IS NOT NULL
GROUP BY cost_currency;

-- name: csat_nps
SELECT
    100.0 * COUNT(CASE WHEN feedback_type = 'csat' AND score BETWEEN 4 AND 5 THEN 1 END)
        / NULLIF(COUNT(CASE WHEN feedback_type = 'csat' AND score BETWEEN 1 AND 5 THEN 1 END), 0) AS csat_pct,
    100.0 * (COUNT(CASE WHEN feedback_type = 'nps' AND score BETWEEN 9 AND 10 THEN 1 END)
             - COUNT(CASE WHEN feedback_type = 'nps' AND score BETWEEN 0 AND 6 THEN 1 END))
        / NULLIF(COUNT(CASE WHEN feedback_type = 'nps' AND score BETWEEN 0 AND 10 THEN 1 END), 0) AS nps
FROM feedback
WHERE created_at >= :period_start AND created_at < :period_end;

-- name: local_seller_activity
WITH updated_offers AS (
    SELECT seller_id, COUNT(*) AS offers_updated FROM product_offers
    WHERE seller_id IS NOT NULL AND last_updated_at >= :period_start AND last_updated_at < :period_end
    GROUP BY seller_id
), sold AS (
    SELECT seller_id, currency, COUNT(*) AS paid_orders, SUM(total_amount) AS gmv_minor
    FROM orders
    WHERE status IN ('paid', 'fulfilled', 'delivered')
      AND paid_at >= :period_start AND paid_at < :period_end
    GROUP BY seller_id, currency
)
SELECT s.id AS seller_id, s.city, COALESCE(o.offers_updated, 0) AS offers_updated,
       p.currency, p.paid_orders, p.gmv_minor
FROM sellers AS s
LEFT JOIN updated_offers AS o ON o.seller_id = s.id
LEFT JOIN sold AS p ON p.seller_id = s.id
WHERE o.seller_id IS NOT NULL OR p.seller_id IS NOT NULL
ORDER BY s.id, p.currency;
