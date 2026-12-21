# Incrementality and incident methodology

## Rollout

Intent-to-treat city rollout difference-in-differences. Early cohort Bengaluru, Hyderabad, Pune and Chennai launched June 1 (week 9). The remaining five cities launched July 27 (week 17). Compare weekly mean outcomes in weeks 1–8 and 9–16. Use the not-yet-treated cohort as control. This estimates the realized effect of availability, incorporating voluntary restaurant adoption and any organic cannibalisation, rather than comparing self-selected advertisers to non-advertisers.

For each city compute post minus pre mean GMV and delivered orders. Subtract the five-city control mean change from the four-city treated mean change. Multiply by 32 treated city-weeks to estimate early-cohort total incremental outcomes. The denominator is charged spend of ₹1,905,952.83 in those 32 city-weeks. The matched naive attribution estimate is ₹6,935,577 / spend = 3.64x.

Estimated incremental orders 1,891 (conservative 95% interval −995 to 4,778); GMV ₹922,348 (−₹1,123,890 to ₹2,968,585); incremental ROAS 0.48x (−0.59x to 1.56x). City-level uncertainty uses independent city changes, standard error sqrt(s²_early/4 + s²_late/5) and t critical 3.182 with three degrees of freedom. This assumes independent city shocks. Enumerate all 126 possible groups of four cities for a two-sided permutation sensitivity (GMV p=.254; orders p=.095). Exact randomization inference requires exchangeability of rollout timing, which was not established.

Parallel trends: compare trends plotted by cohort, and placebo difference between weeks 1–4 and 5–8 before treatment. GMV placebo +₹15,093 per city-week (95% interval −₹51,863 to ₹82,049; p=.468); orders +13.1 (−95.0 to 121.2; p=.730). No statistically detectable pre-gap change, but substantial placebo uncertainty and potentially material pre-existing trends. Only nine cities, weather/festivals and city-specific changes can confound the result. No all-treated comparison after late launch is used. The effect is aggregate GMV; restaurant-level redistribution is not separately identified.

## Kolkata incident

Week 20 GMV ₹1,895,020; week 21 ₹1,498,844 (−₹396,176, −20.91%). Exact sequential decomposition GMV = sessions × delivered orders/sessions × delivered GMV/order. Replace traffic, then conversion, then AOV while holding the other factors at their previous or already replaced levels. Traffic −₹27,176, conversion −₹335,507 and AOV −₹33,493. Conversion accounts for 84.7% of the dip. Order attempts were nearly flat (3,523 to 3,485); payment failures rose from 53 to 648.

Android 7.4.0 with UPI had 606 failures in 940 attempts (64.47%); version 7.4.1 UPI in the same week had 5/260 (1.92%) and remaining 7.3.5 UPI had 4/323 (1.24%). Android UPI baseline in weeks 19, 20 and 22 was 69/4,405 (1.57%). Excess failed attempts estimate = 606 − 940 × 69/4,405 = 591.3. Failed baskets total ₹356,833. Assuming baseline failures have mean segment basket value ₹584.99, excess lost item GMV ≈ ₹348,220 (about 88% of the observed gap). Retries, selection, concurrent releases and unobserved payment processor changes limit causal certainty. Logs and a version rollback or controlled experiment would confirm the mechanism. Failure rates return to 1.64% citywide in week 22. The national GMV change is +0.67%; segment-level alerts are warranted.
