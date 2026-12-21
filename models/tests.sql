SELECT 'orders_unique' test,COUNT(*)-COUNT(DISTINCT order_id) failures FROM orders
UNION ALL SELECT 'clicks_unique',COUNT(*)-COUNT(DISTINCT click_id) FROM ad_clicks
UNION ALL SELECT 'restaurants_unique',COUNT(*)-COUNT(DISTINCT restaurant_id) FROM restaurants
UNION ALL SELECT 'campaigns_unique',COUNT(*)-COUNT(DISTINCT campaign_id) FROM campaigns
UNION ALL SELECT 'orders_required',COUNT(*) FROM orders WHERE order_id IS NULL OR restaurant_id IS NULL OR order_ts IS NULL OR status IS NULL OR items_value_inr IS NULL
UNION ALL SELECT 'clicks_required',COUNT(*) FROM ad_clicks WHERE click_id IS NULL OR restaurant_id IS NULL OR customer_id IS NULL OR click_ts IS NULL OR cost_inr IS NULL
UNION ALL SELECT 'orders_restaurant_fk',COUNT(*) FROM orders o LEFT JOIN restaurants r USING(restaurant_id) WHERE r.restaurant_id IS NULL
UNION ALL SELECT 'campaign_restaurant_fk',COUNT(*) FROM campaigns c LEFT JOIN restaurants r USING(restaurant_id) WHERE r.restaurant_id IS NULL
UNION ALL SELECT 'click_campaign_fk',COUNT(*) FROM ad_clicks k LEFT JOIN campaigns c USING(campaign_id) WHERE c.campaign_id IS NULL
UNION ALL SELECT 'click_campaign_restaurant',COUNT(*) FROM ad_clicks k JOIN campaigns c USING(campaign_id) WHERE k.restaurant_id<>c.restaurant_id
UNION ALL SELECT 'impression_campaign_fk',COUNT(*) FROM ad_impressions i LEFT JOIN campaigns c USING(campaign_id) WHERE c.campaign_id IS NULL
UNION ALL SELECT 'attribution_unique',COUNT(*)-COUNT(DISTINCT order_id) FROM attribution
UNION ALL SELECT 'attribution_window',COUNT(*) FROM attribution a JOIN orders o USING(order_id) JOIN ad_clicks k USING(click_id) WHERE o.status<>'delivered' OR o.customer_id<>k.customer_id OR o.restaurant_id<>k.restaurant_id OR k.click_ts>o.order_ts OR k.click_ts<datetime(o.order_ts,'-7 days')
UNION ALL SELECT 'impressions_bounds',COUNT(*) FROM ad_impressions WHERE impressions<0 OR viewable_impressions<0 OR viewable_impressions>impressions
UNION ALL SELECT 'nonnegative_spend',COUNT(*) FROM ad_clicks WHERE cost_inr<0;
