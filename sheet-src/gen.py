import json, os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
exec(open(os.path.join(HERE,'data.py')).read())
# 2026-27 results are filled in by bowl_update.py
_res=os.path.join(HERE,'bowl-results-2026.json')
RES=json.load(open(_res)) if os.path.exists(_res) else {}
S26=[(r[:7]+tuple(RES.get(r[0]+'|'+r[3],[None,None]))+(r[9],)) if r[7] is None else r for r in S26]
def conv(S):
    out=[]
    for r in S:
        d=dict(d=r[0],t=r[1],b=r[2],p=r[3],o=r[4],sp=r[5],c=r[6],ps=r[7],os=r[8],ot=r[9])
        if len(r)>10 and r[10]:d['k']=r[10]
        out.append(d)
    return out
srt=lambda S:sorted(S,key=lambda r:r[0])
D=[dict(id="2026-27",label="2026–27",mode="stars",img="sheet-img/2026-27.jpg",picks=conv(S26),note="Star play = confidence, 1 to 3 stars. Spreads are the lines on the sheet (Betonline line check, Dec 14). Times are Central. Units are figured at −110 whatever the posted price."),
   dict(id="2025-26",label="2025–26",mode="stars",img="sheet-img/2025-26.jpg",picks=conv(S25),note="Star play = confidence, 1 to 4 stars. Spreads are the lines on the sheet; ML = moneyline. Times as listed on the sheet (CT)."),
   dict(id="2024-25",label="2024–25",mode="num",img="sheet-img/2024-25.jpg",picks=conv(S24),note="Confidence is the 1 to 4 rating on that year's sheet (higher = more confident). Spreads are the lines on the sheet. Times as listed (CT)."),
   dict(id="2023-24",label="2023–24",mode="num",img="sheet-img/2023-24.jpg",picks=conv(srt(S23)),note="Confidence is the 1 to 5 rating on that year's sheet; each pick was also marked Lock or Lean. Spreads are the lines on the sheet."),
   dict(id="2022-23",label="2022–23",mode="num",img="sheet-img/2022-23.jpg",picks=conv(srt(S22)),note="That year's list had the pick and spread only, with no confidence ratings."),
   dict(id="2021-22",label="2021–22",mode="num",img="sheet-img/2021-22.jpg",picks=conv(S21),note="No confidence ratings that year: each pick was a Hammer (the big plays) or a Like. Units are 1u per game. Two picks, Central Michigan and Washington State, never played as listed (Arizona and Sun Bowls canceled) and are left out of the record.")]
t=open(''+HERE+'/tpl.html').read()
t=t.replace('/*FONTS*/',open(os.path.join(HERE,'fonts.css')).read()).replace('/*DATA*/',json.dumps(D,ensure_ascii=False))
t=t.replace('/*BL*/',open(os.path.join(HERE,'bowlkeys.json')).read())
t=t.replace('/*TID*/',open(os.path.join(HERE,'teamids.json')).read())
open(os.path.join(ROOT,'sheet.html'),'w').write(t)

# ---- feed for the Home Screen widget (small JSON, fetched from GitHub Pages)
import datetime
def grade(r):
    if r[7] is None: return "U",None
    v=r[7]-r[8]+(r[5] or 0)
    return ("W" if v>0 else "L" if v<0 else "P"),v
def stake(r): return r[6] if r[6] is not None else 1
def agg(S):
    w=l=p=0;u=0.0
    for r in S:
        g,_=grade(r)
        if g=="W":w+=1;u+=stake(r)*100/110
        elif g=="L":l+=1;u-=stake(r)
        elif g=="P":p+=1
    return dict(w=w,l=l,p=p,u=round(u,2))
def at(r):
    h,m=r[1].split(" ")[0].split(":");h=int(h)%12+(12 if r[1].endswith("PM") else 0)
    d=datetime.datetime.fromisoformat(r[0]).replace(hour=h,minute=int(m),tzinfo=datetime.timezone(datetime.timedelta(hours=-6)))
    return int(d.timestamp()*1000)
allS=[("2026-27",S26),("2025-26",S25),("2024-25",S24),("2023-24",S23),("2022-23",S22),("2021-22",S21)]
allr=[r for _,S in allS for r in S]
feed=dict(season=dict(label="2026-27",**agg(S26)),all=agg(allr),seasons=[dict(label=l,**agg(S)) for l,S in allS],
 picks=[dict(at=at(r),p=r[3],o=r[4],sp=r[5],c=r[6],b=r[2],g=grade(r)[0],m=grade(r)[1],ps=r[7],os=r[8]) for r in sorted(S26,key=at)])
json.dump(feed,open(os.path.join(ROOT,'sheet-data.json'),'w'),separators=(',',':'),ensure_ascii=False)
