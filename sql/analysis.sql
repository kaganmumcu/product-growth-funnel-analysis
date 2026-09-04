-- Reproducible SQLite views for the synthetic product-growth dataset.

DROP VIEW IF EXISTS overall_summary;
DROP VIEW IF EXISTS weekly_summary;
DROP VIEW IF EXISTS channel_weekly;
DROP VIEW IF EXISTS channel_summary;
DROP VIEW IF EXISTS channel_change;

CREATE VIEW overall_summary AS
SELECT
    SUM(signups) AS signups,
    SUM(activated_users) AS activated_users,
    SUM(paid_conversions) AS paid_conversions,
    SUM(revenue_usd) AS revenue_usd,
    SUM(support_tickets) AS support_tickets,
    1.0 * SUM(activated_users) / SUM(signups) AS activation_rate,
    1.0 * SUM(paid_conversions) / SUM(signups) AS paid_conversion_rate,
    1.0 * SUM(revenue_usd) / SUM(signups) AS revenue_per_signup,
    100.0 * SUM(support_tickets) / SUM(signups) AS tickets_per_100_signups
FROM growth;

CREATE VIEW weekly_summary AS
SELECT
    week_start,
    SUM(signups) AS signups,
    SUM(activated_users) AS activated_users,
    SUM(paid_conversions) AS paid_conversions,
    SUM(revenue_usd) AS revenue_usd,
    SUM(support_tickets) AS support_tickets,
    1.0 * SUM(activated_users) / SUM(signups) AS activation_rate,
    1.0 * SUM(paid_conversions) / SUM(signups) AS paid_conversion_rate,
    100.0 * SUM(support_tickets) / SUM(signups) AS tickets_per_100_signups
FROM growth
GROUP BY week_start
ORDER BY week_start;

CREATE VIEW channel_weekly AS
SELECT
    week_start,
    acquisition_channel,
    signups,
    activated_users,
    paid_conversions,
    revenue_usd,
    support_tickets,
    1.0 * activated_users / signups AS activation_rate,
    1.0 * paid_conversions / signups AS paid_conversion_rate,
    1.0 * revenue_usd / signups AS revenue_per_signup,
    100.0 * support_tickets / signups AS tickets_per_100_signups
FROM growth
ORDER BY week_start, acquisition_channel;

CREATE VIEW channel_summary AS
SELECT
    acquisition_channel,
    SUM(signups) AS signups,
    SUM(activated_users) AS activated_users,
    SUM(paid_conversions) AS paid_conversions,
    SUM(revenue_usd) AS revenue_usd,
    SUM(support_tickets) AS support_tickets,
    1.0 * SUM(activated_users) / SUM(signups) AS activation_rate,
    1.0 * SUM(paid_conversions) / SUM(signups) AS paid_conversion_rate,
    1.0 * SUM(revenue_usd) / SUM(signups) AS revenue_per_signup,
    100.0 * SUM(support_tickets) / SUM(signups) AS tickets_per_100_signups
FROM growth
GROUP BY acquisition_channel
ORDER BY paid_conversion_rate DESC;

CREATE VIEW channel_change AS
WITH boundaries AS (
    SELECT MIN(week_start) AS first_week, MAX(week_start) AS last_week
    FROM growth
), endpoints AS (
    SELECT
        acquisition_channel,
        MAX(CASE WHEN week_start = first_week THEN signups END) AS first_signups,
        MAX(CASE WHEN week_start = last_week THEN signups END) AS last_signups,
        MAX(CASE WHEN week_start = first_week THEN paid_conversions END) AS first_paid,
        MAX(CASE WHEN week_start = last_week THEN paid_conversions END) AS last_paid,
        MAX(CASE WHEN week_start = first_week THEN support_tickets END) AS first_tickets,
        MAX(CASE WHEN week_start = last_week THEN support_tickets END) AS last_tickets
    FROM growth
    CROSS JOIN boundaries
    GROUP BY acquisition_channel
)
SELECT
    acquisition_channel,
    first_signups,
    last_signups,
    1.0 * (last_signups - first_signups) / first_signups AS signup_growth_rate,
    1.0 * first_paid / first_signups AS first_paid_conversion_rate,
    1.0 * last_paid / last_signups AS last_paid_conversion_rate,
    100.0 * (
        1.0 * last_paid / last_signups - 1.0 * first_paid / first_signups
    ) AS paid_conversion_change_pp,
    first_tickets,
    last_tickets,
    1.0 * (last_tickets - first_tickets) / first_tickets AS ticket_growth_rate
FROM endpoints
ORDER BY paid_conversion_change_pp;
