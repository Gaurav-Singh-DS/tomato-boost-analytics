"""Generate a deterministic two-page, vector executive PDF using standard Python."""
from pathlib import Path
import textwrap

ROOT=Path(__file__).resolve().parent
W,H=595,842
INK="0.09 0.22 0.18"; GREEN="0.03 0.47 0.35"; ORANGE="0.91 0.43 0.25"; GREY="0.34 0.43 0.39"
pages=[]
def start():
    global commands
    commands=[]
def text(x,y,s,size=11,bold=False,color=INK):
    s=s.replace("\\","\\\\").replace("(","\\(").replace(")","\\)")
    commands.append(f"BT /{'F2' if bold else 'F1'} {size} Tf {color} rg {x} {y} Td ({s}) Tj ET")
def rect(x,y,w,h,color):
    commands.append(f"{color} rg {x} {y} {w} {h} re f")
def wrap(x,y,body,width=84,size=11,spacing=15):
    for line in textwrap.wrap(body,width):
        text(x,y,line,size);y-=spacing
    return y
def title(kicker,heading,sub):
    rect(0,825,595,17,GREEN);text(42,790,kicker,10,True,GREEN);text(42,754,heading,26,True);text(42,731,sub,11,color=GREY)
def footer(page):
    rect(42,43,511,1,"0.82 0.87 0.83");text(42,26,"TOMATO BOOST  |  6 APR - 4 OCT 2026  |  Executive readout",9,color=GREY);text(530,26,str(page),9,color=GREY)
def end():
    pages.append("\n".join(commands).encode('latin-1'))

start()
title("01 / BOOST ECONOMICS","Attribution overstates growth","Nine cities | 26 study weeks | INR, delivered item GMV")
for x,label,value in [(42,"SALES ROAS","3.79x"),(216,"INCREMENTAL ROAS","0.48x"),(390,"INCREMENTAL ORDERS","1,891")]:
    rect(x,637,163,72,"0.91 0.95 0.92");text(x+9,685,label,9,True,GREEN);text(x+9,651,value,28,True)
text(42,608,"What the rollout tells us",15,True)
y=wrap(42,589,"Boost generated INR 7.77m in charges on 804,876 clicks. Last-touch, seven-day attribution assigns INR 29.44m in delivered item GMV to ads. The observed sales ROAS exceeds the 3x claim under this contract.")
y=wrap(42,y-10,"For incremental impact, compare the four June-launch cities with five July-launch cities over weeks 9-16, using weeks 1-8 as baseline. Estimated additional delivered orders: 1,891; GMV: INR 922k on INR 1.91m spend.")
text(42,y-15,"Attributed vs. incremental ROAS in the same rollout window",11,True)
y-=40
for label,val,col in [("Attributed (last click)",3.64,GREEN),("Incremental (rollout)",.48,ORANGE)]:
    text(42,y+5,label,10);rect(208,y,280*val/4,14,col);text(215+280*val/4,y+2,f"{val:.2f}x",10,True);y-=25
y=wrap(42,y-5,"95% conservative city-level interval: incremental ROAS -0.59x to 1.56x; orders -995 to 4,778. Pre-period placebo p=.47 for GMV; rollout permutation p=.25. Nine cities imply low precision. Selection into adoption and city shocks limit inference.")
text(42,y-18,"Pricing and targeting decisions",15,True)
y=wrap(42,y-38,"Keep Boost available but replace the blanket 3x promise with attributed and incremental measures. Pilot lower CPC bids and caps where marginal returns look weak; randomise budget or eligibility at restaurant level within cities. Measure incremental delivered GMV and restaurant contribution margin before raising prices.")
y=wrap(42,y-9,"Target experiments toward under-discovered restaurants, with holdouts for existing high-organic-demand restaurants. Use incremental return and retention as the decision criteria. The current data do not identify restaurant-level causal ROI.")
footer(1);end()

start()
title("02 / INCIDENT & ACTIONS","Kolkata's checkout failure","Week 21 | 24-30 August 2026")
for x,label,value in [(42,"GMV DECLINE","20.9%"),(216,"GMV LOST","INR 396k"),(390,"UPI 7.4.0 FAILURES","64.5%")]:
    rect(x,637,163,72,"0.91 0.95 0.92");text(x+9,685,label,9,True,GREEN);text(x+9,651,value,25,True)
text(42,608,"Week 20 to week 21 GMV bridge",15,True)
y=580
for label,val in [("Traffic",27176),("Conversion",335507),("Order value",33493)]:
    text(42,y+5,label,10);rect(170,y,310*val/335507,14,ORANGE);text(177+310*val/335507,y+2,f"-{val:,.0f}",10,True);y-=27
y=wrap(42,y-6,"Traffic fell just 1.4%; delivered conversion fell from 17.01% to 13.95%. Payment failures jumped from 53 to 648 despite nearly flat attempts. Conversion explains 85% of the observed GMV decline.")
text(42,y-15,"Strong evidence of a release-specific UPI incident",15,True)
y=wrap(42,y-35,"Android 7.4.0 UPI recorded 606 failures in 940 attempts (64.5%). In week 21, 7.4.1 UPI was 5/260 (1.9%) and 7.3.5 UPI was 4/323 (1.2%). Neighbouring weeks' Android UPI baseline was 69/4,405 (1.6%).")
y=wrap(42,y-9,"Estimated excess failed attempts: 591. Excess failed basket GMV: about INR 348k, or 88% of the dip. This assumes the baseline failure rate and basket values apply; retries and payment logs are unavailable. Week 22 city failure rate recovered to 1.6%.")
text(42,y-16,"Act now",15,True)
y=wrap(42,y-36,"Engineering: inspect UPI gateway errors and Android release logs, verify the fix, gate new releases on payment success by version, and alert on segment failure rates. Ads: monitor conversion by city and version before changing budgets during incidents.")
y=wrap(42,y-9,"Finance: report attributed ROAS separately from rollout estimates. Data: deduplicate 1,200 repeated order IDs, canonicalise 368 city aliases and exclude 400 missing IDs from attribution. National GMV rose 0.67% in week 21, masking the local issue.")
footer(2);end()

objects=[b"<< /Type /Catalog /Pages 2 0 R >>",b"<< /Type /Pages /Kids [5 0 R 7 0 R] /Count 2 >>",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"]
for i,page in enumerate(pages):
    objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {6+i*2} 0 R >>".encode())
    objects.append(f"<< /Length {len(page)} >>\nstream\n".encode()+page+b"\nendstream")
output=bytearray(b"%PDF-1.4\n")
offsets=[0]
for i,obj in enumerate(objects,1):
    offsets.append(len(output));output.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
startxref=len(output)
output.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
for offset in offsets[1:]:output.extend(f"{offset:010d} 00000 n \n".encode())
output.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{startxref}\n%%EOF\n".encode())
(ROOT/'output/executive-readout.pdf').write_bytes(output)
