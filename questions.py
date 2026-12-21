"""Canonical business queries, shared by reports and analyst."""
QUESTIONS = [
("What was total GMV over the six months?", "SELECT SUM(gmv) value FROM fact_order"),
("How many restaurants ran Boost at least once?", "SELECT COUNT(DISTINCT restaurant_id) value FROM campaigns WHERE start_date<='2026-10-04' AND end_date>='2026-04-06'"),
("What is the overall CTR of Boost?", "SELECT SUM(clicks)*1.0/NULLIF(SUM(impressions),0) value FROM ads_week"),
("What share of Boost clicks led to an order?", "SELECT SUM(converting_clicks)*1.0/NULLIF(SUM(clicks),0) value FROM ads_week"),
("What was total ad spend?", "SELECT SUM(spend) value FROM ads_week"),
("What is the ROAS of Boost the way sales measures it?", "SELECT SUM(attributed_gmv)*1.0/NULLIF(SUM(spend),0) value FROM ads_week"),
("Which city has the highest CTR?", "SELECT city value,SUM(clicks)*1.0/NULLIF(SUM(impressions),0) ctr FROM ads_week GROUP BY city ORDER BY ctr DESC LIMIT 1"),
("Which cuisine converts clicks to orders best?", "SELECT cuisine value,SUM(converting_clicks)*1.0/NULLIF(SUM(clicks),0) conversion_rate FROM ads_week GROUP BY cuisine ORDER BY conversion_rate DESC LIMIT 1"),
("After launch, is the average order value different at restaurants that ran Boost?", "WITH groups AS (SELECT o.restaurant_id IN (SELECT restaurant_id FROM campaigns) advertiser,AVG(gmv) aov FROM fact_order o JOIN dim_city c USING(city) WHERE o.date>=c.launch_date AND status='delivered' GROUP BY advertiser) SELECT MAX(CASE WHEN advertiser=1 THEN aov END)-MAX(CASE WHEN advertiser=0 THEN aov END) value,MAX(CASE WHEN advertiser=1 THEN aov END) boost_aov,MAX(CASE WHEN advertiser=0 THEN aov END) non_boost_aov FROM groups"),
("Which week had the lowest GMV in Kolkata, and by how much did it fall?", "WITH series AS (SELECT week,gmv,LAG(gmv) OVER(ORDER BY week) prior FROM city_week WHERE city='Kolkata') SELECT week value,gmv,prior,gmv-prior change,(gmv-prior)/NULLIF(prior,0) change_pct FROM series ORDER BY gmv LIMIT 1"),
("What share of orders were cancelled, and what share failed at payment?", "SELECT SUM(status='cancelled')*1.0/COUNT(*) value,SUM(status='payment_failed')*1.0/COUNT(*) payment_failure_rate FROM fact_order"),
("Which restaurant spent the most on Boost, and how much?", "SELECT r.name value,a.restaurant_id,SUM(spend) spend FROM ads_week a JOIN restaurants r USING(restaurant_id) GROUP BY a.restaurant_id ORDER BY spend DESC LIMIT 1"),
("What share of all ad spend comes from the top 10% of advertisers?", "WITH spend AS (SELECT restaurant_id,SUM(spend) amount FROM ads_week GROUP BY restaurant_id HAVING SUM(spend)>0),ranked AS (SELECT amount,ROW_NUMBER() OVER(ORDER BY amount DESC,restaurant_id) rank,COUNT(*) OVER() n FROM spend) SELECT SUM(CASE WHEN rank<=(n+9)/10 THEN amount ELSE 0 END)/SUM(amount) value FROM ranked"),
("How did all-India GMV change in week 21 compared with week 20?", "SELECT (SUM(CASE WHEN week=21 THEN gmv ELSE 0 END)-SUM(CASE WHEN week=20 THEN gmv ELSE 0 END))/SUM(CASE WHEN week=20 THEN gmv ELSE 0 END) value,SUM(CASE WHEN week=20 THEN gmv ELSE 0 END) week20,SUM(CASE WHEN week=21 THEN gmv ELSE 0 END) week21 FROM city_week WHERE week IN (20,21)"),
("How many distinct customers clicked an ad and then ordered from that restaurant?", "SELECT COUNT(DISTINCT customer_id) value FROM fact_attributed_order"),
]
