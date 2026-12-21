"""Read-only semantic SQL planner. All SQL is generated from approved templates."""
import difflib
import json
import re
import sqlite3
from pathlib import Path
import yaml
from questions import QUESTIONS

ROOT = Path(__file__).resolve().parent
DB = ROOT / "output/boost.sqlite"
METRICS = yaml.safe_load((ROOT/"models/metrics.yaml").read_text())["metrics"]
CITIES = ['Ahmedabad','Bengaluru','Chennai','Delhi','Hyderabad','Jaipur','Kolkata','Mumbai','Pune']
ALIASES = {'bangalore':'Bengaluru','calcutta':'Kolkata','bombay':'Mumbai','new delhi':'Delhi'}
MATCHES = [
    ('payment_failure_rate',r'payment fail|failed payment|fail(?:ed|ure)? at payment'),
    ('cancellation_rate',r'cancel'),
    ('conversion_rate',r'click.*(?:convert|conversion|led to|lead to|resulted in|turned into)|conversion rate|cvr|converts clicks'),
    ('incremental_roas',r'incremental.*roas|iroas'),
    ('roas',r'roas|return on ad spend'),
    ('attributed_gmv',r'attributed (?:gmv|revenue)|ad-driven (?:gmv|revenue)'),
    ('attributed_orders',r'attributed orders|ad-driven orders'),
    ('aov',r'aov|average order value'),
    ('viewable_ctr',r'viewable.*(?:ctr|click.through rate)'),
    ('ctr',r'ctr|click.through rate'),
    ('spend',r'\bspend\b|spent|ad cost|advertising cost'),
    ('impressions',r'impression'),
    ('clicks',r'clicks?'),
    ('gmv',r'gmv|gross merchandise value'),
    ('order_attempts',r'order attempts'),
    ('orders',r'orders?'),
    ('revenue',r'revenue'),
]
def literal(v):
    return "'" + v.replace("'","''") + "'"
def connect():
    db=sqlite3.connect(f'file:{DB}?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA query_only=ON')
    allowed={sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION,sqlite3.SQLITE_RECURSIVE}
    db.set_authorizer(lambda action,*_: sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY)
    return db

def norm(q):
    return re.sub(r'[^a-z0-9%]+',' ',q.lower()).strip()

def plan(question, db):
    q=norm(question)
    if re.search(r'\b(delete|drop|update|insert|alter|truncate|create|replace|grant|revoke|write|modify|overwrite|execute|attach|detach|pragma|vacuum|remove)\b',q):
        return None,"I can only read and analyse data. Data changes are refused."
    if not q:
        return None,"What metric and time period would you like to analyse?"
    for canonical, sql in QUESTIONS:
        if q==norm(canonical):
            return sql,None
    # Close paraphrases are matched only at a high threshold, and only without conflicting scope.
    similarities=[(difflib.SequenceMatcher(None,q,norm(c)).ratio(),s) for c,s in QUESTIONS]
    score,sql=max(similarities)
    if score>=.92:
        return sql,None
    if re.search(r'\b(?:incremental orders|incremental gmv|incremental roas|iroas)\b',q):
        if re.search(r'\b(week|month|restaurant|cuisine|last|city)\b',q):
            return None,"The causal estimate is available for early-launch cities in weeks 9–16. Do you want that rollout estimate?"
        metric='delivered_orders' if 'incremental orders' in q else 'gmv'
        result=f"(AVG(CASE WHEN early=1 THEN delta END)-AVG(CASE WHEN early=0 THEN delta END))*32"
        if 'roas' in q:
            result += "/(SELECT SUM(spend) FROM ads_week WHERE city IN ('Bengaluru','Hyderabad','Pune','Chennai') AND week BETWEEN 9 AND 16)"
        return f"""WITH changes AS (SELECT city,city IN ('Bengaluru','Hyderabad','Pune','Chennai') early,AVG(CASE WHEN week BETWEEN 9 AND 16 THEN {metric} END)-AVG(CASE WHEN week BETWEEN 1 AND 8 THEN {metric} END) delta FROM city_week GROUP BY city) SELECT {result} value FROM changes""",None
    if re.search(r'\b(why|root cause|caused|dip)\b',q):
        if 'kolkata' in q or 'week 21' in q:
            return "SELECT platform||' '||app_version||' '||payment_method value,payment_failed,attempts,payment_failed*1.0/attempts failure_rate,gmv FROM city_segment_week WHERE city='Kolkata' AND week=21 ORDER BY payment_failed DESC LIMIT 1",None
    if re.search(r'\b(how many|number of|count of|total)\b.*\b(advertisers|restaurants.*(?:boost|advertis))',q):
        return QUESTIONS[1][1],None
    if ('distinct' in q or 'unique' in q) and 'customer' in q and 'click' in q and 'order' in q:
        return QUESTIONS[14][1],None
    if 'average order value' in q and ('post launch' in q or 'after launch' in q) and ('boost' in q or 'advertis' in q):
        return QUESTIONS[8][1],None
    if 'lowest' in q and 'kolkata' in q and 'week' in q and 'gmv' in q:
        return QUESTIONS[9][1],None
    if 'gmv' in q and 'week 21' in q and 'week 20' in q and re.search(r'change|fall|drop|growth|difference|compare|versus|vs',q) and not any(c.lower() in q for c in CITIES):
        return QUESTIONS[13][1],None
    if 'top 10' in q and ('spend' in q or 'advertiser' in q) and ('share' in q or '%' in q):
        return QUESTIONS[12][1],None
    if 'share' in q and 'cancel' in q and 'payment' in q:
        return QUESTIONS[10][1],None
    if 'budget' in q and 'campaign' in q:
        return None,"Do you mean the sum of daily campaign budgets, or total scheduled budget over all active campaign days?"
    if re.search(r'\b(?:active|running) campaigns?\b',q):
        dates={'april':('2026-04-06','2026-04-30'),'may':('2026-05-01','2026-05-31'),'june':('2026-06-01','2026-06-30'),'july':('2026-07-01','2026-07-31'),'august':('2026-08-01','2026-08-31'),'september':('2026-09-01','2026-09-30'),'october':('2026-10-01','2026-10-04')}
        selected=[dates[m] for m in dates if re.search(r'\b'+m+r'\b',q)]
        if len(selected)!=1:
            return None,"Which calendar month should I use for active campaigns?"
        first,last=selected[0]
        return f"SELECT COUNT(*) value FROM campaigns WHERE start_date<={literal(last)} AND end_date>={literal(first)}",None
    available=[(m,p) for m,p in MATCHES if re.search(p,q)]
    if not available:
        return None,"Which metric do you mean? For example GMV, ad spend, CTR, click conversion, ROAS or delivered orders."
    metric=available[0][0]
    if metric=='revenue':
        return None,"Do you mean delivered item GMV, ad-attributed GMV, or Tomato's click revenue (ad spend)?"
    if 'conversion' in q and 'session' in q:
        return None,"Do you mean delivered orders per app session, or the Boost click conversion rate?"
    if metric=='conversion_rate' and 'click' not in q and 'boost' not in q and 'ad ' not in q and 'cvr' not in q:
        return None,"Do you mean Boost click-to-delivered-order conversion, or app session-to-order conversion?"
    if metric not in METRICS:
        return None,"Which metric and reporting period should I use?"
    spec=METRICS[metric]; source=spec['source']; expr=spec['expression']
    filters=[]
    cities=[c for c in CITIES if re.search(r'\b'+c.lower()+r'\b',q)]
    cities += [c for alias,c in ALIASES.items() if re.search(r'\b'+alias+r'\b',q)]
    cities=sorted(set(cities))
    if cities: filters.append("city IN ("+','.join(map(literal,cities))+")")
    weeks=re.findall(r'\bweeks? (\d{1,2})(?:\s*(?:to|through|and|vs|versus)\s*(?:week\s*)?(\d{1,2}))?',q)
    compare=bool(re.search(r'\b(vs|versus|compared|compare|change|growth)\b',q))
    week_numbers=[]
    for first,last in weeks:
        week_numbers.extend([int(first)]+([int(last)] if last else []))
    if week_numbers:
        if any(w<1 or w>26 for w in week_numbers): return None,"Please specify a study week from 1 to 26."
        if len(week_numbers)==2 and not compare:
            filters.append(f"week BETWEEN {min(week_numbers)} AND {max(week_numbers)}")
        else: filters.append("week IN ("+','.join(map(str,week_numbers))+")")
    if 'last week' in q or 'this week' in q or 'today' in q:
        return None,"The extract ends on 4 October 2026. Which study week should I use?"
    months={'april':4,'may':5,'june':6,'july':7,'august':8,'september':9,'october':10}
    selected=[m for name,m in months.items() if re.search(r'\b'+name+r'\b',q)]
    if selected:
        if source=='ads_week':
            source="(SELECT k.restaurant_id,k.city,k.cuisine,k.date,COUNT(*) clicks,SUM(k.cost_inr) spend,SUM(EXISTS(SELECT 1 FROM attribution a WHERE a.click_id=k.click_id)) converting_clicks,0 impressions,0 viewable_impressions,0 attributed_orders,0 attributed_gmv FROM fact_click k GROUP BY k.restaurant_id,k.date UNION ALL SELECT restaurant_id,city,cuisine,date,0,0,0,SUM(impressions),SUM(viewable_impressions),0,0 FROM fact_impression GROUP BY restaurant_id,date UNION ALL SELECT k.restaurant_id,k.city,k.cuisine,k.date,0,0,0,0,0,COUNT(*),SUM(o.gmv) FROM fact_attributed_order o JOIN fact_click k USING(click_id) GROUP BY k.restaurant_id,k.date)"
        filters.append("CAST(strftime('%m',date) AS INTEGER) IN ("+','.join(map(str,selected))+")")
    cuisines=[r[0] for r in db.execute("SELECT DISTINCT cuisine FROM restaurants") if re.search(r'\b'+re.escape(r[0].lower())+r'\b',q)]
    if 'restaurant' in q or cuisines or 'cuisine' in q:
        if source=='fact_order':
            source="(SELECT o.*,r.cuisine FROM fact_order o JOIN restaurants r USING(restaurant_id))"
        if cuisines: filters.append("cuisine IN ("+','.join(map(literal,cuisines))+")")
    ids=re.findall(r'\br[a-z]{3}\d{3}\b',q)
    if ids: filters.append("restaurant_id IN ("+','.join(literal(x.upper()) for x in ids)+")")
    if re.search(r'\b(android|ios|web)\b',q):
        if source!='fact_order': return None,"Platform breakdown is supported for order metrics; which order metric should I use?"
        platforms=re.findall(r'\b(android|ios|web)\b',q)
        filters.append("platform IN ("+','.join(map(literal,platforms))+")")
    dimension=None
    rank=bool(re.search(r'\b(highest|lowest|best|worst|top|bottom|most|least)\b',q))
    for dim,pattern in [('city',r'\b(?:cities|city)\b'),('cuisine',r'\b(?:cuisines|cuisine)\b'),('restaurant_id',r'\brestaurants?\b'),('week',r'\b(?:weekly|by week|each week|weeks)\b')]:
        if re.search(pattern,q) and (rank or re.search(r'\b(by|per|each|across|breakdown|trend)\b',q)):
            dimension=dim;break
    if compare and len(week_numbers)==2: dimension='week'
    elif compare and len(cities)>1: dimension='city'
    if rank and not dimension:
        return None,"Which dimension should I rank: city, cuisine, restaurant, or week?"
    if selected and dimension=='week' and metric in ['ctr','roas','spend','clicks','impressions']:
        return None,"Please choose calendar months or study-week grouping."
    where=' WHERE '+' AND '.join(filters) if filters else ''
    if dimension:
        limit=''
        if rank:
            top=re.search(r'\b(?:top|bottom) (\d+)\b',q)
            limit=' LIMIT '+str(min(int(top.group(1)),100) if top else 1)
        direction='ASC' if re.search(r'\b(lowest|worst|bottom|least)\b',q) else 'DESC'
        return f"SELECT {dimension} label,{expr} value FROM {source}{where} GROUP BY {dimension} HAVING value IS NOT NULL ORDER BY "+(f"value {direction}" if rank else dimension)+limit,None
    return f"SELECT {expr} value FROM {source}{where}",None

def ask(question):
    with connect() as db:
        sql,message=plan(question,db)
        if message: return dict(answer=message,value=None,sql=""),[]
        try:
            rows=[dict(row) for row in db.execute(sql)]
        except sqlite3.Error:
            return dict(answer="I could not resolve that metric and filter combination. Please specify a metric and city or study week.",value=None,sql=""),[]
    if not rows or rows[0].get('value',None) is None and len(rows[0])==1:
        return dict(answer="No matching data for that scope.",value=None,sql=sql),rows
    value=rows[0].get('value',rows[0].get('label'))
    if 'label' in rows[0] and len(rows)==1: value=rows[0]['label']
    def fmt(v):
        if isinstance(v,float):return f"{v:,.4f}".rstrip('0').rstrip('.')
        if isinstance(v,int):return f"{v:,}"
        return str(v)
    q=norm(question)
    metric=next((m for m,p in MATCHES if re.search(p,q)),None)
    def display(k,v):
        if not isinstance(v,(float,int)):
            return fmt(v)
        if 'rate' in k or k in ('ctr','change_pct') or (k=='value' and metric in ('ctr','viewable_ctr','conversion_rate','cancellation_rate','payment_failure_rate')):
            return f"{v:.2%}"
        if k=='value' and metric in ('roas','incremental_roas'):
            return f"{v:.2f}x"
        if k=='value' and metric in ('gmv','spend','aov','attributed_gmv') and len(rows)==1 and len(rows[0])==1:
            return f"INR {v:,.2f}"
        return fmt(v)
    answer="; ".join(", ".join(f"{k.replace('_',' ')}: {display(k,v)}" for k,v in row.items()) for row in rows[:26])
    if sql==QUESTIONS[8][1]:
        answer=f"Boost restaurants have an AOV of INR {rows[0]['boost_aov']:.2f}; non-Boost restaurants have INR {rows[0]['non_boost_aov']:.2f}. Difference: INR {value:.2f}."
    elif sql==QUESTIONS[12][1]:
        answer=f'The top 10% of advertisers account for {value:.2%} of all ad spend.'
    elif sql==QUESTIONS[13][1]:
        answer=f"National GMV changed by {value:.2%} from week 20 (INR {rows[0]['week20']:,.0f}) to week 21 (INR {rows[0]['week21']:,.0f})."
    elif sql==QUESTIONS[9][1]:
        answer=f"Kolkata's minimum GMV was in week {value}: INR {rows[0]['gmv']:,.0f}, down {abs(rows[0]['change_pct']):.2%} or INR {abs(rows[0]['change']):,.0f} from the prior week."
    elif len(rows)==1 and len(rows[0])==1 and value is not None:
        labels={'ctr':'CTR','viewable_ctr':'Viewable CTR','roas':'ROAS','incremental_roas':'Incremental ROAS','gmv':'GMV','aov':'AOV'}
        label=labels.get(metric,metric.replace('_',' ').title()) if metric else 'Result'
        answer=f"{label}: {display('value',value)}."

    return dict(answer=answer,value=value,sql=sql),rows
