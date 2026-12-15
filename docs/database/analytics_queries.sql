-- Run one named statement at a time with SQLAlchemy text() and bound UTC parameters.
-- Periods are half-open [start, end). See README.md for event and parameter definitions.

-- name: north_star
WITH started AS (
    SELECT session_id, MIN(occurred_at) AS started_at
    FROM analytics_events
    WHERE event_type = 'gift_search_started' AND session_id IS NOT NULL
      AND (entity_type IS NULL OR entity_type <> 'ai_conversation')
      AND occurred_at >= :period_start AND occurred_at < :period_end
    GROUP BY session_id
), converted AS (
    SELECT s.session_id
    FROM started AS s
    WHERE EXISTS (
        SELECT 1 FROM analytics_events AS e
        WHERE e.session_id = s.session_id AND e.occurred_at >= s.started_at
          AND e.occurred_at < :period_end
          AND e.event_type IN ('marketplace_outbound_clicked', 'seller_checkout_clicked')
    )
)
SELECT COUNT(*) AS started_sessions, (SELECT COUNT(*) FROM converted) AS purchase_intent_sessions,
       100.0 * (SELECT COUNT(*) FROM converted) / NULLIF(COUNT(*), 0) AS north_star_pct
FROM started;

-- name: active_users
SELECT COUNT(DISTINCT CASE WHEN started_at >= :dau_start THEN user_id END) AS dau,
       COUNT(DISTINCT CASE WHEN started_at >= :wau_start THEN user_id END) AS wau,
       COUNT(DISTINCT user_id) AS mau
FROM user_sessions
WHERE user_id IS NOT NULL AND started_at >= :mau_start AND started_at < :as_of;

-- name: retention
-- Supply a UTC signup cohort and the three corresponding UTC calendar-day intervals.
WITH cohort AS (
    SELECT u.id,
           MAX(CASE WHEN s.started_at >= :d1_start AND s.started_at < :d1_end THEN 1 ELSE 0 END) AS d1,
           MAX(CASE WHEN s.started_at >= :d7_start AND s.started_at < :d7_end THEN 1 ELSE 0 END) AS d7,
           MAX(CASE WHEN s.started_at >= :d30_start AND s.started_at < :d30_end THEN 1 ELSE 0 END) AS d30
    FROM users AS u
    LEFT JOIN user_sessions AS s
           ON s.user_id = u.id AND s.started_at >= :d1_start
          AND s.started_at < :d30_end AND s.started_at < :as_of
    WHERE u.created_at >= :cohort_start AND u.created_at < :cohort_end
    GROUP BY u.id
)
SELECT COUNT(*) AS cohort_size,
       CASE WHEN :as_of >= :d1_end THEN 100.0 * SUM(d1) / NULLIF(COUNT(*), 0) END AS d1_pct,
       CASE WHEN :as_of >= :d7_end THEN 100.0 * SUM(d7) / NULLIF(COUNT(*), 0) END AS d7_pct,
       CASE WHEN :as_of >= :d30_end THEN 100.0 * SUM(d30) / NULLIF(COUNT(*), 0) END AS d30_pct
FROM cohort;

-- name: recommendation_ctr
WITH views AS (
    SELECT session_id, gift_request_id, entity_id, MIN(occurred_at) AS viewed_at
    FROM analytics_events
    WHERE event_type = 'product_viewed' AND entity_type = 'recommendation'
      AND session_id IS NOT NULL AND gift_request_id IS NOT NULL
      AND occurred_at >= :period_start AND occurred_at < :period_end
    GROUP BY session_id, gift_request_id, entity_id
), clicks AS (
    SELECT v.entity_id
    FROM views AS v
    WHERE EXISTS (
        SELECT 1 FROM analytics_events AS e
        WHERE e.session_id = v.session_id AND e.gift_request_id = v.gift_request_id
          AND e.entity_type = 'recommendation' AND e.entity_id = v.entity_id
          AND e.event_type = 'product_clicked'
          AND e.occurred_at >= v.viewed_at AND e.occurred_at < :period_end
    )
)
SELECT COUNT(*) AS views, (SELECT COUNT(*) FROM clicks) AS clicked_views,
       100.0 * (SELECT COUNT(*) FROM clicks) / NULLIF(COUNT(*), 0) AS ctr_pct
FROM views;

-- name: gift_funnel
WITH started AS (
    SELECT gift_request_id, session_id, MIN(occurred_at) AS started_at
    FROM analytics_events
    WHERE event_type = 'gift_search_started' AND gift_request_id IS NOT NULL AND session_id IS NOT NULL
      AND (entity_type IS NULL OR entity_type <> 'ai_conversation')
      AND occurred_at >= :period_start AND occurred_at < :period_end
    GROUP BY gift_request_id, session_id
), generated AS (
    SELECT s.*, (SELECT MIN(e.occurred_at) FROM analytics_events AS e
                 WHERE e.session_id = s.session_id AND e.gift_request_id = s.gift_request_id
                   AND e.event_type = 'ideas_generated'
                   AND e.occurred_at >= s.started_at AND e.occurred_at < :period_end) AS generated_at
    FROM started AS s
), viewed AS (
    SELECT g.*, (SELECT MIN(e.occurred_at) FROM analytics_events AS e
                 WHERE e.session_id = g.session_id AND e.gift_request_id = g.gift_request_id
                   AND e.event_type = 'product_viewed'
                   AND e.occurred_at >= g.generated_at AND e.occurred_at < :period_end) AS viewed_at
    FROM generated AS g
), clicked AS (
    SELECT v.*, (SELECT MIN(e.occurred_at) FROM analytics_events AS e
                 WHERE e.session_id = v.session_id AND e.gift_request_id = v.gift_request_id
                   AND e.event_type = 'product_clicked'
                   AND e.occurred_at >= v.viewed_at AND e.occurred_at < :period_end) AS clicked_at
    FROM viewed AS v
), checkout AS (
    SELECT c.*, (SELECT MIN(e.occurred_at) FROM analytics_events AS e
                 WHERE e.session_id = c.session_id AND e.gift_request_id = c.gift_request_id
                   AND e.event_type IN ('marketplace_outbound_clicked', 'seller_checkout_clicked')
                   AND e.occurred_at >= c.clicked_at AND e.occurred_at < :period_end) AS checkout_at
    FROM clicked AS c
)
SELECT COUNT(*) AS started, COUNT(generated_at) AS generated, COUNT(viewed_at) AS viewed,
       COUNT(clicked_at) AS clicked, COUNT(checkout_at) AS purchase_intent,
       100.0 * COUNT(checkout_at) / NULLIF(COUNT(*), 0) AS end_to_end_pct
FROM checkout;

-- name: assistant_chat_funnel
WITH started AS (
    SELECT gift_request_id, MIN(occurred_at) AS started_at
    FROM analytics_events
    WHERE event_type = 'gift_search_started' AND entity_type = 'ai_conversation'
      AND gift_request_id IS NOT NULL AND occurred_at >= :period_start AND occurred_at < :period_end
    GROUP BY gift_request_id
), generated AS (
    SELECT DISTINCT s.gift_request_id
    FROM started AS s
    JOIN analytics_events AS e ON e.gift_request_id = s.gift_request_id
    WHERE e.event_type = 'ideas_generated' AND e.entity_type = 'ai_conversation'
      AND e.occurred_at >= s.started_at AND e.occurred_at < :period_end
)
SELECT COUNT(*) AS started, (SELECT COUNT(*) FROM generated) AS generated,
       100.0 * (SELECT COUNT(*) FROM generated) / NULLIF(COUNT(*), 0) AS generation_pct
FROM started;

-- name: feature_usage
SELECT event_type, COUNT(*) AS event_count, COUNT(DISTINCT user_id) AS users,
       COUNT(DISTINCT session_id) AS sessions
FROM analytics_events
WHERE occurred_at >= :period_start AND occurred_at < :period_end
GROUP BY event_type
ORDER BY event_count DESC, event_type;

-- name: unavailable_at_mvp
SELECT 'revenue_arpu_arppu_take_rate' AS metric, NULL AS value, 'insufficient_data' AS status
UNION ALL SELECT 'tokens_conversion', NULL, 'insufficient_data'
UNION ALL SELECT 'generation_billing_and_cost', NULL, 'insufficient_data'
UNION ALL SELECT 'csat_nps', NULL, 'insufficient_data'
UNION ALL SELECT 'seller_activity', NULL, 'insufficient_data';
