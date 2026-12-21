"""Compute rollout effects, week-21 bridge, quality checks and answer table."""
import csv
import itertools
import json
import math
import sqlite3
import statistics as st
from pathlib import Path
from questions import QUESTIONS

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"

def records(db, sql):
    return [dict(r) for r in db.execute(sql)]

def did(db, metric, pre, post):
    rows = records(db, f"SELECT city,week,{metric} y FROM city_week WHERE week BETWEEN {pre[0]} AND {post[1]}")
    cities = sorted({r['city'] for r in rows})
    early = {'Bengaluru','Hyderabad','Pune','Chennai'}
    changes = {}
    for city in cities:
        changes[city] = st.mean(r['y'] for r in rows if r['city']==city and post[0]<=r['week']<=post[1])-st.mean(r['y'] for r in rows if r['city']==city and pre[0]<=r['week']<=pre[1])
    a = [changes[c] for c in cities if c in early]
    b = [changes[c] for c in cities if c not in early]
    effect = st.mean(a)-st.mean(b)
    va,vb=st.variance(a)/len(a),st.variance(b)/len(b)
    se=math.sqrt(va+vb)
    # Conservative t critical value with 3 df (smaller group minus one).
    interval=[effect-3.182*se,effect+3.182*se]
    permutations=[]
    for group in itertools.combinations(cities,4):
        permutations.append(st.mean(changes[c] for c in group)-st.mean(changes[c] for c in cities if c not in group))
    p=sum(abs(x)>=abs(effect)-1e-9 for x in permutations)/len(permutations)
    scale=4*(post[1]-post[0]+1)
    return dict(metric=metric,pre=pre,post=post,effect_per_city_week=effect,ci_per_city_week=interval,incremental=effect*scale,ci=[x*scale for x in interval],permutation_p=p,city_changes=changes)

def main():
    db=sqlite3.connect(OUT/"boost.sqlite")
    db.row_factory=sqlite3.Row
    answers=[dict(question=q,sql=s,results=records(db,s)) for q,s in QUESTIONS]
    tests=records(db,(ROOT/"models/tests.sql").read_text())
    effects={m:did(db,m,(1,8),(9,16)) for m in ['gmv','delivered_orders']}
    placebos={m:did(db,m,(1,4),(5,8)) for m in effects}
    early_spend=records(db,"SELECT SUM(spend) spend,SUM(attributed_gmv) attributed_gmv FROM ads_week WHERE city IN ('Bengaluru','Hyderabad','Pune','Chennai') AND week BETWEEN 9 AND 16")[0]
    incremental_roas=effects['gmv']['incremental']/early_spend['spend']
    trends=records(db,"SELECT week,CASE WHEN city IN ('Bengaluru','Hyderabad','Pune','Chennai') THEN 'Early' ELSE 'Late' END cohort,AVG(gmv) gmv,AVG(delivered_orders) delivered_orders FROM city_week GROUP BY week,cohort ORDER BY week,cohort")
    traffic=records(db,"SELECT w.week,w.gmv,w.delivered_orders,w.attempts,t.sessions FROM city_week w JOIN (SELECT city,week,SUM(sessions) sessions FROM traffic_week GROUP BY city,week)t USING(city,week) WHERE city='Kolkata' AND week IN (20,21)")
    w20,w21=traffic
    s0,s1=w20['sessions'],w21['sessions']
    c0,c1=w20['delivered_orders']/s0,w21['delivered_orders']/s1
    a0,a1=w20['gmv']/w20['delivered_orders'],w21['gmv']/w21['delivered_orders']
    bridge=dict(traffic=(s1-s0)*c0*a0,conversion=s1*(c1-c0)*a0,aov=s1*c1*(a1-a0),traffic_rows=traffic,conversion_rates=[c0,c1],aovs=[a0,a1])
    segments=records(db,"SELECT week,platform,app_version,payment_method,SUM(attempts) attempts,SUM(delivered_orders) delivered_orders,SUM(payment_failed) payment_failed,SUM(cancelled) cancelled,SUM(gmv) gmv FROM city_segment_week WHERE city='Kolkata' AND week IN (19,20,21,22) GROUP BY week,platform,app_version,payment_method ORDER BY week,platform,app_version,payment_method")
    audit=records(db,"SELECT 'missing_customer' issue,COUNT(*) n FROM orders WHERE customer_id='' UNION ALL SELECT 'city_alias',COUNT(*) FROM orders o JOIN restaurants r USING(restaurant_id) WHERE o.city<>r.city UNION ALL SELECT 'prelaunch_click',COUNT(*) FROM fact_click k JOIN dim_city c USING(city) WHERE k.date<c.launch_date UNION ALL SELECT 'out_of_campaign_click',COUNT(*) FROM ad_clicks k JOIN campaigns c USING(campaign_id) WHERE date(k.click_ts)<start_date OR date(k.click_ts)>end_date")
    result=dict(answers=answers,tests=tests,effects=effects,placebos=placebos,early_spend=early_spend,incremental_roas=incremental_roas,incremental_roas_ci=[x/early_spend['spend'] for x in effects['gmv']['ci']],trends=trends,bridge=bridge,segments=segments,audit=audit)
    (OUT/"analysis.json").write_text(json.dumps(result,indent=2))
    with (OUT/"answer_table.csv").open("w",newline="") as f:
        writer=csv.writer(f);writer.writerow(["question","answer","sql"])
        for a in answers: writer.writerow([a['question'],json.dumps(a['results']),a['sql']])
    print(json.dumps({k:v for k,v in result.items() if k not in ['trends','segments','answers']},indent=2))
    for i,a in enumerate(answers,1): print(i,a['results'])
if __name__=='__main__':main()
