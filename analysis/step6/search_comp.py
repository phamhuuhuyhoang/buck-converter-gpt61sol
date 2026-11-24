from pathlib import Path
import numpy as np,itertools,json
R=Path(__file__).resolve().parent
f=np.geomspace(30,62500,500);s=2j*np.pi*f
cs=list(itertools.product([.08,.15],[.0001,.0006],[200,2000],[.00102,.00138],[11.25,12.6],[.000582,.000618],[12500,25000],[2e-6,6e-6]))
base=[]
for C,e,P,gm,g,rs,fi,d in cs:
 a=P/6.25**2;z=(1+s*C*e)/(s*C*(1-a*e)-a)
 base.append(gm*6/(g*rs)*z/(1+s/(2*np.pi*fi))*np.exp(-s*d))
base=np.array(base)
rng=np.random.default_rng(446);rows=[]
for i in range(2400):
 rc=10**rng.uniform(3,4.7);cc=10**rng.uniform(-9,-6.5);cf=10**rng.uniform(-11,-8.5);cff=10**rng.uniform(-10,-7.2)
 zc=(rc+1/(s*cc))/(1+s*cf*(rc+1/(s*cc)))
 beta=.096*(1+s*9517*cff)/(1+s*(9417*1000/10417+100)*cff)
 z=base*(zc*beta);db=20*np.log10(abs(z));idx=np.argmax(db<0,axis=1)
 if min(idx)==0 or max(idx)==499:continue
 a=np.arange(len(cs));j=idx;frac=db[a,j-1]/(db[a,j-1]-db[a,j]);fc=np.exp(np.log(f[j-1])*(1-frac)+np.log(f[j])*frac)
 ph=np.unwrap(np.angle(z),axis=1)*180/np.pi;ph-=np.where(ph[:,0]>0,360,0)[:,None];pm=180+ph[a,j-1]*(1-frac)+ph[a,j]*frac
 ok=bool(pm.min()>=45 and fc.max()<=12500 and fc.min()>=2500)
 score=(10000 if ok else 0)+min(pm.min(),60)*20+min(fc.min(),4000)/10-max(0,fc.max()-12500)/10
 rows.append(dict(Rcomp=rc,Ccomp=cc,Chf=cf,Cff=cff,PMmin=float(pm.min()),fcmin=float(fc.min()),fcmax=float(fc.max()),pass_screen=ok,score=float(score)))
rows.sort(key=lambda x:x['score'],reverse=True)
(R/'results/comp_search.json').write_text(json.dumps(dict(scope='Exploratory assumed actuator model; no vendor model qualification; C80..150mF',passes=sum(x['pass_screen']for x in rows),top=rows[:15]),indent=2)+'\n');print(json.dumps(rows[:3],indent=2),flush=True)
