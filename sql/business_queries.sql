-- =====================================================================================
-- Tourism Intelligence - business queries (SQLite). Each block starts with @name/@title/@description.
-- Ratings exist only for the 30 attractions that appear in the transactions table; catalogue-only rows
-- (has_transactions = 0) are excluded from any rating statistic automatically by the joins.
-- =====================================================================================

-- @name: Q01_top_rated_attractions
-- @title: Top-rated attractions (minimum 100 visits)
-- @description: Highest average rating among attractions with enough reviews to be meaningful.
SELECT attraction, destination, type_label, COUNT(*) AS visits, ROUND(AVG(rating),3) AS avg_rating
FROM v_visits GROUP BY attraction_id HAVING COUNT(*) >= 100
ORDER BY avg_rating DESC, visits DESC LIMIT 10;

-- @name: Q02_most_visited_attractions
-- @title: Most visited attractions
-- @description: Visit volume, share of all visits and average rating per attraction.
SELECT attraction, destination, type_label, COUNT(*) AS visits,
       ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM transactions),2) AS share_pct, ROUND(AVG(rating),3) AS avg_rating
FROM v_visits GROUP BY attraction_id ORDER BY visits DESC LIMIT 10;

-- @name: Q03_monthly_trends
-- @title: Monthly tourism pattern (all years pooled)
-- @description: Seasonality of visit volume and satisfaction by calendar month.
SELECT visit_month, COUNT(*) AS visits, ROUND(AVG(rating),3) AS avg_rating,
       ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM transactions),2) AS share_pct
FROM transactions GROUP BY visit_month ORDER BY visit_month;

-- @name: Q04_yearly_trends
-- @title: Yearly visits with year-over-year change
-- @description: Annual volume, average rating and YoY growth (2020-2022 are sparse in the source data).
WITH y AS (SELECT visit_year, COUNT(*) AS visits, AVG(rating) AS avg_rating FROM transactions GROUP BY visit_year)
SELECT visit_year, visits, ROUND(avg_rating,3) AS avg_rating,
       ROUND(100.0*(visits - LAG(visits) OVER (ORDER BY visit_year)) / LAG(visits) OVER (ORDER BY visit_year),1) AS yoy_pct
FROM y ORDER BY visit_year;

-- @name: Q05_country_visitor_distribution
-- @title: Visitor origin - top 15 countries
-- @description: Which countries send the most visits, their share, and satisfaction.
SELECT user_country, COUNT(*) AS visits, COUNT(DISTINCT user_id) AS visitors,
       ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM transactions),2) AS share_pct, ROUND(AVG(rating),3) AS avg_rating
FROM v_visits GROUP BY user_country ORDER BY visits DESC LIMIT 15;

-- @name: Q06_continent_analysis
-- @title: Continent-wise visitors, visits and ratings
-- @description: Origin continents compared on size, activity and satisfaction.
SELECT user_continent, COUNT(DISTINCT user_id) AS visitors, COUNT(*) AS visits,
       ROUND(1.0*COUNT(*)/COUNT(DISTINCT user_id),2) AS visits_per_visitor, ROUND(AVG(rating),3) AS avg_rating
FROM v_visits GROUP BY user_continent ORDER BY visits DESC;

-- @name: Q07_attraction_type_performance
-- @title: Attraction type performance
-- @description: Volume and quality by detailed attraction type, including the share of 1-2 star ratings.
SELECT type_label, COUNT(DISTINCT attraction_id) AS attractions, COUNT(*) AS visits, ROUND(AVG(rating),3) AS avg_rating,
       ROUND(100.0*SUM(rating<=2)/COUNT(*),2) AS low_rating_pct
FROM v_visits GROUP BY type_label ORDER BY visits DESC;

-- @name: Q08_visit_mode_analysis
-- @title: Visit mode mix and satisfaction
-- @description: Distribution of travel party types and their average rating.
SELECT visit_mode, COUNT(*) AS visits, ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM transactions),2) AS share_pct,
       ROUND(AVG(rating),3) AS avg_rating
FROM v_visits GROUP BY visit_mode ORDER BY visits DESC;

-- @name: Q09_visit_mode_by_continent
-- @title: Visit mode share within each origin continent
-- @description: Percentage of each continent's visits made as Business/Couples/Family/Friends/Solo.
SELECT user_continent, visit_mode, COUNT(*) AS visits,
       ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (PARTITION BY user_continent),2) AS pct_within_continent
FROM v_visits GROUP BY user_continent, visit_mode ORDER BY user_continent, pct_within_continent DESC;

-- @name: Q10_repeat_visitors
-- @title: Repeat visitor analysis
-- @description: One-time vs repeat visitors and how their ratings differ.
WITH u AS (SELECT user_id, COUNT(*) AS n, AVG(rating) AS avg_r FROM transactions GROUP BY user_id)
SELECT CASE WHEN n=1 THEN '1 visit' WHEN n=2 THEN '2 visits' WHEN n<=5 THEN '3-5 visits' ELSE '6+ visits' END AS visitor_segment,
       COUNT(*) AS users, ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM u),2) AS pct_of_users, ROUND(AVG(avg_r),3) AS avg_rating
FROM u GROUP BY visitor_segment ORDER BY MIN(n);

-- @name: Q11_same_attraction_repeats
-- @title: Attractions most often revisited by the same user
-- @description: Number of users who rated the same attraction more than once (genuine repeat visits).
SELECT attraction, COUNT(DISTINCT user_id) AS users_who_returned,
       ROUND(100.0*COUNT(DISTINCT user_id)/(SELECT COUNT(DISTINCT user_id) FROM v_visits v2 WHERE v2.attraction_id=v.attraction_id),2) AS pct_of_its_users
FROM v_visits v WHERE occurrence > 1 GROUP BY attraction_id ORDER BY users_who_returned DESC LIMIT 10;

-- @name: Q12_rating_distribution
-- @title: Rating distribution
-- @description: How ratings are spread; shows how skewed towards 4-5 stars the data is.
SELECT rating, COUNT(*) AS visits, ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM transactions),2) AS pct FROM transactions GROUP BY rating ORDER BY rating;

-- @name: Q13_underperforming_attractions
-- @title: Underperforming attractions
-- @description: Attractions (>=100 visits) rated below the overall average, with their share of 1-2 star ratings.
SELECT attraction, destination, type_label, COUNT(*) AS visits, ROUND(AVG(rating),3) AS avg_rating,
       ROUND((SELECT AVG(rating) FROM transactions),3) AS overall_avg,
       ROUND(100.0*SUM(rating<=2)/COUNT(*),2) AS low_rating_pct
FROM v_visits GROUP BY attraction_id
HAVING COUNT(*) >= 100 AND AVG(rating) < (SELECT AVG(rating) FROM transactions)
ORDER BY avg_rating ASC;

-- @name: Q14_improvement_opportunity_score
-- @title: Improvement opportunity: high volume x low satisfaction
-- @description: Opportunity score = visits x (overall average - attraction average) for below-average attractions; a larger score means more visitors are affected.
SELECT attraction, destination, COUNT(*) AS visits, ROUND(AVG(rating),3) AS avg_rating,
       ROUND(COUNT(*) * ((SELECT AVG(rating) FROM transactions) - AVG(rating)),1) AS opportunity_score
FROM v_visits GROUP BY attraction_id HAVING AVG(rating) < (SELECT AVG(rating) FROM transactions)
ORDER BY opportunity_score DESC LIMIT 10;

-- @name: Q15_seasonal_patterns
-- @title: Season x destination demand
-- @description: Calendar-season visit counts and ratings for each destination (Bali, Malang, Yogyakarta).
SELECT destination, season, COUNT(*) AS visits, ROUND(AVG(rating),3) AS avg_rating,
       ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (PARTITION BY destination),2) AS pct_of_destination
FROM v_visits GROUP BY destination, season ORDER BY destination, visits DESC;

-- @name: Q16_user_segmentation
-- @title: User segmentation (activity x satisfaction)
-- @description: Rule-based segments: Loyal advocates, Frequent critics, Occasional fans, Occasional critics.
WITH u AS (SELECT user_id, COUNT(*) AS n, AVG(rating) AS r FROM transactions GROUP BY user_id)
SELECT CASE WHEN n>=3 AND r>=4 THEN 'Loyal advocates (3+ visits, avg>=4)'
            WHEN n>=3 THEN 'Frequent critics (3+ visits, avg<4)'
            WHEN r>=4 THEN 'Occasional fans (<=2 visits, avg>=4)'
            ELSE 'Occasional critics (<=2 visits, avg<4)' END AS segment,
       COUNT(*) AS users, ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM u),2) AS pct_users, ROUND(AVG(r),3) AS avg_rating
FROM u GROUP BY segment ORDER BY users DESC;

-- @name: Q17_destination_performance
-- @title: Destination performance
-- @description: Bali vs Malang vs Yogyakarta: attractions, visits, rating and domestic share.
SELECT destination, COUNT(DISTINCT attraction_id) AS attractions, COUNT(*) AS visits, ROUND(AVG(rating),3) AS avg_rating,
       ROUND(100.0*AVG(is_domestic),2) AS domestic_pct
FROM v_visits GROUP BY destination ORDER BY visits DESC;

-- @name: Q18_domestic_vs_international
-- @title: Domestic vs international visitors
-- @description: Do visitors from Indonesia rate differently from international visitors?
SELECT CASE WHEN is_domestic=1 THEN 'Domestic (Indonesia)' ELSE 'International' END AS visitor_origin,
       COUNT(*) AS visits, ROUND(AVG(rating),3) AS avg_rating, ROUND(100.0*SUM(rating<=2)/COUNT(*),2) AS low_rating_pct
FROM v_visits GROUP BY is_domestic;

-- @name: Q19_top_origin_per_destination
-- @title: Top 3 origin countries for each destination
-- @description: Window-function ranking of source markets per destination.
SELECT * FROM (
  SELECT destination, user_country, COUNT(*) AS visits,
         RANK() OVER (PARTITION BY destination ORDER BY COUNT(*) DESC) AS rnk
  FROM v_visits GROUP BY destination, user_country) WHERE rnk <= 3 ORDER BY destination, rnk;

-- @name: Q20_peak_month_per_attraction
-- @title: Peak month for each attraction
-- @description: The calendar month with the most visits for each of the 10 busiest attractions.
SELECT attraction, visit_month AS peak_month, visits FROM (
  SELECT attraction, visit_month, COUNT(*) AS visits,
         ROW_NUMBER() OVER (PARTITION BY attraction_id ORDER BY COUNT(*) DESC) AS rn,
         SUM(COUNT(*)) OVER (PARTITION BY attraction_id) AS total
  FROM v_visits GROUP BY attraction_id, visit_month) WHERE rn = 1 ORDER BY total DESC LIMIT 10;

-- @name: Q21_mode_by_attraction_type
-- @title: Which attraction types attract which travel parties
-- @description: Share of Family/Couples/Friends/Solo/Business visits within each attraction type.
SELECT type_label, visit_mode, COUNT(*) AS visits,
       ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (PARTITION BY type_label),2) AS pct_within_type
FROM v_visits GROUP BY type_label, visit_mode HAVING SUM(1) > 0 ORDER BY type_label, pct_within_type DESC;

-- @name: Q22_growth_2015_vs_2019
-- @title: Attraction growth between 2015 and 2019 (pre-pandemic)
-- @description: Which attractions grew or shrank most between two full pre-pandemic years.
SELECT attraction, SUM(visit_year=2015) AS visits_2015, SUM(visit_year=2019) AS visits_2019,
       ROUND(100.0*(SUM(visit_year=2019)-SUM(visit_year=2015))/NULLIF(SUM(visit_year=2015),0),1) AS growth_pct
FROM v_visits GROUP BY attraction_id HAVING SUM(visit_year=2015) >= 20 ORDER BY growth_pct DESC LIMIT 12;

-- @name: Q23_region_visit_mode_rating
-- @title: Satisfaction by origin region and travel party
-- @description: Region x visit-mode cells with at least 150 visits (highest and lowest satisfaction).
SELECT user_region, visit_mode, COUNT(*) AS visits, ROUND(AVG(rating),3) AS avg_rating
FROM v_visits GROUP BY user_region, visit_mode HAVING COUNT(*) >= 150 ORDER BY avg_rating DESC LIMIT 15;

-- @name: Q24_catalogue_coverage
-- @title: Attraction catalogue coverage (rated vs unrated)
-- @description: How many catalogue attractions have ratings; shows the cold-start gap in the supplied data.
SELECT type_group, SUM(has_transactions) AS rated_attractions, SUM(1-has_transactions) AS unrated_catalogue_rows, COUNT(*) AS total
FROM attractions GROUP BY type_group ORDER BY total DESC;

-- @name: Q25_data_integrity_orphans
-- @title: Referential integrity check (orphan counts)
-- @description: Every count should be 0 - proves foreign keys resolve.
SELECT 'transactions->users' AS check_name, COUNT(*) AS orphans FROM transactions t LEFT JOIN users u USING(user_id) WHERE u.user_id IS NULL
UNION ALL SELECT 'transactions->attractions', COUNT(*) FROM transactions t LEFT JOIN attractions a USING(attraction_id) WHERE a.attraction_id IS NULL
UNION ALL SELECT 'users->cities', COUNT(*) FROM users u LEFT JOIN cities c USING(city_id) WHERE c.city_id IS NULL
UNION ALL SELECT 'attractions->cities', COUNT(*) FROM attractions a LEFT JOIN cities c USING(city_id) WHERE c.city_id IS NULL;
