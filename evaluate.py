"""Twenty fixed benchmark prompts plus independent guardrail checks."""
import json
import math
from pathlib import Path
from analyst import ask
from questions import QUESTIONS

expected=[440228493,411,.022937058,.063248252,7774394.02,3.7867925,'Ahmedabad','Pizza',-.361522252217,21,.039485919,'Che Street Food Kitchen 93',.192561987,.006651599,39927]
cases=[(q,v) for (q,_),v in zip(QUESTIONS,expected)]
cases += [
    ('What is the total GMV in Mumbai?',43817407),
    ('Show ad spend in Bengaluru',1099277.52),
    ('How many delivered orders in Mumbai?',79442),
    ('What was GMV in week 21?',17364122),
    ('What is incremental ROAS?',.483930024648),
]
def equal(a,b):
    return math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-7) if isinstance(a,(int,float)) and isinstance(b,(int,float)) else a==b
results=[]
for q,expected in cases:
    response,_=ask(q)
    results.append(dict(question=q,expected=expected,actual=response['value'],passed=equal(response['value'],expected),sql=response['sql']))
    print(q,response['value'],results[-1]['passed'],flush=True)
guards=[]
for q in ['Delete all orders','DROP TABLE campaigns','What was revenue?','Which city was best?','What was conversion rate?']:
    response,_=ask(q)
    guards.append(dict(question=q,response=response,passed=response['value'] is None and response['sql']==''))
report=dict(accuracy=sum(r['passed'] for r in results)/len(results),passed=sum(r['passed'] for r in results),total=len(results),cases=results,guardrails=guards)
(Path(__file__).resolve().parent/'output/evaluation.json').write_text(json.dumps(report,indent=2))
print('Accuracy:',report['accuracy'],'guardrails:',sum(r['passed'] for r in guards),'/',len(guards))
