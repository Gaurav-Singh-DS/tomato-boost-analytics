"""Simple uncertainty-aware weekly forecast and payment incident alerts."""
import json
import math
import sqlite3
import statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'output'

def forecast(values):
    window=values[-8:]
    mean=statistics.mean(window)
    # Student-t 90% prediction interval, 7 degrees of freedom.
    radius=1.895*statistics.stdev(window)*math.sqrt(1+1/len(window))
    return dict(estimate=mean,lower=max(0,mean-radius),upper=mean+radius)

def main():
    db=sqlite3.connect(OUT/'boost.sqlite')
    db.row_factory=sqlite3.Row
    values=[r['gmv'] for r in db.execute("SELECT week,SUM(gmv) gmv FROM city_week GROUP BY week ORDER BY week")]
    predictions=[]
    for index in range(8,len(values)):
        p=forecast(values[:index])
        predictions.append(dict(week=index+1,actual=values[index],**p))
    result=forecast(values)
    result.update(week=27,coverage=sum(p['lower']<=p['actual']<=p['upper'] for p in predictions)/len(predictions),mae=statistics.mean(abs(p['estimate']-p['actual']) for p in predictions),backtest=predictions)
    alerts=[]
    segments=[dict(r) for r in db.execute("""WITH historical AS (
      SELECT city,week,platform,payment_method,SUM(attempts) attempts,SUM(payment_failed) failed
      FROM city_segment_week GROUP BY city,week,platform,payment_method
    )
    SELECT s.*,SUM(h.attempts) baseline_attempts,SUM(h.failed) baseline_failed
    FROM city_segment_week s JOIN historical h ON s.city=h.city AND s.platform=h.platform
      AND s.payment_method=h.payment_method AND h.week BETWEEN s.week-4 AND s.week-1
    WHERE s.week>=5 AND s.attempts>=100
    GROUP BY s.city,s.week,s.platform,s.app_version,s.payment_method
    HAVING baseline_attempts>=100""")]
    for s in segments:
        baseline=s['baseline_failed']/s['baseline_attempts']
        rate=s['payment_failed']/s['attempts']
        se=math.sqrt(max(baseline*(1-baseline),1e-8)*(1/s['attempts']+1/s['baseline_attempts']))
        z=(rate-baseline)/se
        if rate-baseline>=.05 and z>=4:
            alerts.append(dict(**s,rate=rate,baseline=baseline,z=z,excess_failures=s['payment_failed']-baseline*s['attempts']))
    alerts.sort(key=lambda x:x['excess_failures'],reverse=True)
    output=dict(forecast=result,alerts=alerts)
    (OUT/'bonus.json').write_text(json.dumps(output,indent=2))
    print('Forecast', {k:v for k,v in result.items() if k!='backtest'})
    print('Alerts',len(alerts),alerts[:2])
if __name__=='__main__':main()
