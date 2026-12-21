# Warehouse and metric decisions

The SQLite star-style warehouse preserves source tables and exposes fact views and additive summaries. Dates use IST. Week 1 is Apr 6–12, 2026, then Monday–Sunday through week 26. Currency is INR.

| Entity | Grain / key | Measures and dimensions |
|---|---|---|
| dim_restaurant | restaurant_id | name, canonical city, cuisine, rating, avg_item_price (INR), onboarded_at |
| dim_campaign | campaign_id | restaurant_id, start_date/end_date inclusive, CPC bid and daily budget in INR, objective |
| dim_city | city | launch_date (June 1 early, July 27 late) |
| dim_calendar | city, date | rain_mm, is_festival, festival_name, study week |
| fact_order | order_id | restaurant/customer, canonical city, timestamp/date/week, platform, app_version, payment_method, item value, delivery fee, discounts, status, delivered GMV |
| fact_click | click_id | campaign/restaurant/customer, click timestamp/date/week, platform, city/cuisine, charged cost |
| fact_impression | campaign_id, date | restaurant/city/cuisine, served and viewable impressions |
| sessions | city/date/platform/app_version | app sessions |
| attribution | order_id | last eligible click_id; one attribution per delivered order |
| ads_week | restaurant_id, week | clicks, spend, converting clicks, served/viewable impressions, attributed orders/GMV |
| city_week | city, week | order attempts, delivered orders, delivered GMV |
| restaurant_week | restaurant_id, week | attempts, delivered orders, GMV |
| city_segment_week | city/week/platform/app_version/payment_method | attempt outcomes, GMV |
| traffic_week | city/week/platform/app_version | sessions |

Join facts through their dimension keys or preaggregate before combining to avoid fanout. All ad outcomes in ads_week are assigned to the click date cohort. Total delivered GMV uses the order date.

## Ambiguity resolutions

- GMV = delivered item value before discounts and excluding delivery fees. Item GMV measures basket value; it is distinct from restaurant payout, net revenue and margin. Unsuccessful attempts contribute zero.
- Sales ROAS = attributed delivered item GMV / charged click spend. Include all charged clicks in the observation period. It measures gross attribution. Incremental ROAS uses causal incremental GMV and spend aligned to the early rollout window.
- Attribution = latest prior same-customer, same-restaurant click within seven days with deterministic click ID tie-break. Missing customer IDs cannot be attributed. Click conversion = unique converting clicks / all clicks. Multiple orders on one click count once in conversion and each once in attributed GMV. CTR = clicks / served impressions; viewable CTR is a separate concept. Ratios aggregate numerators and denominators before division. End-of-period click conversions may be censored.
- Active campaign means campaign dates overlap the selected interval; the number of restaurants that ran Boost at least once uses distinct campaign restaurants. Budget concentration uses restaurants with positive spend and rounds the top 10% cohort upward.
- AOV = delivered item GMV / delivered orders; post-launch comparison uses each city's launch date and ever-advertiser classification. It is descriptive and selection-prone.
- Cancellation and payment-failure rates use all deduplicated attempts. Distinct attributed customers use delivered attributed orders. Total orders defaults to delivered orders; attempt count is separate.
- Kolkata minimum weekly GMV compares with its immediately preceding week; national week-21 change uses the same week-20 baseline.

## Data audit

Source orders contain 813,135 records with 1,200 repeated IDs. Keep first occurrence and preserve 811,935 unique attempts. 400 customer IDs are empty and contribute to platform metrics when eligible. Restaurant dimension city corrects 368 alias discrepancies (Bangalore, Bombay, Calcutta, New Delhi). Clicks contain 36 pre-launch records and 368 outside their campaign date bounds. Keep these paid clicks in accounting and record the exceptions; the causal denominator is limited to post-launch early-city weeks. All other source primary-key grains are unique. The warehouse tests cover unique IDs, required fields, relationships, attribution interval and nonnegative spend/impression bounds. Production data quality exceptions are reported separately in analysis.json; all 14 integrity checks passed.
