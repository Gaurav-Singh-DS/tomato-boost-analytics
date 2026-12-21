CREATE INDEX clicks_match ON ad_clicks(restaurant_id,customer_id,click_ts);
CREATE INDEX orders_date ON orders(order_ts);
CREATE INDEX orders_match ON orders(restaurant_id,customer_id,order_ts);
CREATE INDEX clicks_campaign ON ad_clicks(campaign_id);
CREATE VIEW dim_restaurant AS SELECT * FROM restaurants;
CREATE VIEW dim_campaign AS SELECT * FROM campaigns;
CREATE VIEW dim_calendar AS SELECT *, 1+CAST((julianday(date)-julianday('2026-04-06'))/7 AS INTEGER) AS week FROM calendar;
CREATE VIEW dim_city AS SELECT DISTINCT city, CASE WHEN city IN ('Bengaluru','Hyderabad','Pune','Chennai') THEN '2026-06-01' ELSE '2026-07-27' END AS launch_date FROM restaurants;
CREATE VIEW fact_order AS SELECT o.order_id,o.restaurant_id,o.customer_id,r.city,o.order_ts,o.platform,o.app_version,o.payment_method,o.items_value_inr,o.delivery_fee_inr,o.discount_inr,o.status, date(order_ts) AS date, 1+CAST((julianday(date(order_ts))-julianday('2026-04-06'))/7 AS INTEGER) AS week,
 CASE WHEN status='delivered' THEN items_value_inr ELSE 0 END AS gmv FROM orders o JOIN restaurants r USING(restaurant_id);
CREATE VIEW fact_click AS SELECT k.*, r.city,r.cuisine,date(k.click_ts) AS date, 1+CAST((julianday(date(k.click_ts))-julianday('2026-04-06'))/7 AS INTEGER) AS week FROM ad_clicks k JOIN restaurants r USING(restaurant_id);
CREATE VIEW fact_impression AS SELECT i.*,c.restaurant_id,r.city,r.cuisine FROM ad_impressions i JOIN campaigns c USING(campaign_id) JOIN restaurants r USING(restaurant_id);
-- Most recent click from the same customer and restaurant, within seven days.
CREATE TABLE attribution AS
SELECT order_id, (
 SELECT click_id FROM ad_clicks k WHERE k.restaurant_id=o.restaurant_id AND k.customer_id=o.customer_id
 AND k.click_ts<=o.order_ts AND k.click_ts>=datetime(o.order_ts,'-7 days')
 ORDER BY click_ts DESC,click_id DESC LIMIT 1
) AS click_id FROM orders o WHERE status='delivered' AND customer_id<>'';
DELETE FROM attribution WHERE click_id IS NULL;
CREATE UNIQUE INDEX attribution_order ON attribution(order_id);
CREATE INDEX attribution_click ON attribution(click_id);
CREATE VIEW fact_attributed_order AS SELECT o.*, a.click_id,k.campaign_id,k.click_ts FROM attribution a JOIN fact_order o USING(order_id) JOIN ad_clicks k USING(click_id);
CREATE TABLE city_week AS SELECT city,week,COUNT(*) AS attempts,SUM(status='delivered') AS delivered_orders,SUM(gmv) AS gmv FROM fact_order GROUP BY city,week;
CREATE TABLE restaurant_week AS SELECT restaurant_id,city,week,COUNT(*) AS attempts,SUM(status='delivered') AS delivered_orders,SUM(gmv) AS gmv FROM fact_order GROUP BY restaurant_id,city,week;
CREATE TABLE city_segment_week AS SELECT city,week,platform,app_version,payment_method,COUNT(*) attempts,SUM(status='delivered') delivered_orders,SUM(status='cancelled') cancelled,SUM(status='payment_failed') payment_failed,SUM(gmv) gmv FROM fact_order GROUP BY city,week,platform,app_version,payment_method;
CREATE TABLE traffic_week AS SELECT city, 1+CAST((julianday(date)-julianday('2026-04-06'))/7 AS INTEGER) AS week,platform,app_version,SUM(sessions) sessions FROM sessions GROUP BY city,week,platform,app_version;
CREATE TABLE click_summary AS SELECT k.city,k.cuisine,k.restaurant_id,k.week,COUNT(*) clicks,SUM(cost_inr) spend,SUM(EXISTS(SELECT 1 FROM attribution a WHERE a.click_id=k.click_id)) converting_clicks FROM fact_click k GROUP BY k.city,k.cuisine,k.restaurant_id,k.week;
CREATE TABLE impression_summary AS SELECT city,cuisine,restaurant_id,1+CAST((julianday(date)-julianday('2026-04-06'))/7 AS INTEGER) week,SUM(impressions) impressions,SUM(viewable_impressions) viewable_impressions FROM fact_impression GROUP BY city,cuisine,restaurant_id,week;
CREATE TABLE attributed_summary AS SELECT k.city,k.cuisine,k.restaurant_id,k.week,COUNT(*) attributed_orders,SUM(o.gmv) attributed_gmv FROM fact_attributed_order o JOIN fact_click k USING(click_id) GROUP BY k.city,k.cuisine,k.restaurant_id,k.week;
CREATE VIEW ads_week AS WITH keys AS (
 SELECT restaurant_id,week FROM click_summary UNION SELECT restaurant_id,week FROM impression_summary UNION SELECT restaurant_id,week FROM attributed_summary
) SELECT r.restaurant_id,r.city,r.cuisine,keys.week,COALESCE(c.clicks,0) clicks,COALESCE(c.spend,0) spend,COALESCE(c.converting_clicks,0) converting_clicks,COALESCE(i.impressions,0) impressions,COALESCE(i.viewable_impressions,0) viewable_impressions,COALESCE(a.attributed_orders,0) attributed_orders,COALESCE(a.attributed_gmv,0) attributed_gmv FROM keys JOIN restaurants r USING(restaurant_id) LEFT JOIN click_summary c USING(restaurant_id,week) LEFT JOIN impression_summary i USING(restaurant_id,week) LEFT JOIN attributed_summary a USING(restaurant_id,week);
