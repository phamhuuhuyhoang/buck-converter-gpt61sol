import sys,itertools,math,json
from pathlib import Path
sys.path.insert(0,str(Path('design-history/02-power-stage-and-control-screen').resolve()))
from control import *
f=np.logspace(2,5.7,650);w=2*np.pi*f;s=1j*w
corners=[]
for C,R,fi,lag,v,p in itertools.product([.08,.12],[.0001,.0006],[15e3,40e3],[.5e-6,4e-6],[6.175,6.325],[200,2000]):
 g=p/v**2;plant=(1+s*R*C)/(C*s*(1-R*g)-g)*(2*np.pi*fi)/(s+2*np.pi*fi)/(1+s*lag)
 ph=(-np.arctan(w/(2*np.pi*fi))-np.arctan(w*lag)+np.arctan(w*R*C)-np.angle(C*s*(1-R*g)-g))*180/np.pi
 corners.append((plant,ph))
P=np.array([x[0] for x in corners]);phaseP=np.array([x[1] for x in corners]);results=[]
for kp,ki,fz,fh in itertools.product([600,800,1000,1200,1500,2000,2500],[25e6,30e6,35e6,40e6,50e6],[750,1000,1500,2000,3000,5000,10000],[2500,3500,5000,7500,10000]):
 wz=2*np.pi*fz;wp=wz*6.25/.6;wh=2*np.pi*fh
 K=(kp+ki/s)*(1+s/wz)/(1+s/wp)/(1+s/wh)
 phaseK=(-np.arctan(ki/kp/w)+np.arctan(w/wz)-np.arctan(w/wp)-np.arctan(w/wh))*180/np.pi
 db=20*np.log10(abs(P*K));ph=phaseP+phaseK;loc=np.argwhere((db[:,:-1]>0)&(db[:,1:]<=0));pm=[];fc=[]
 for row,k in loc:
  u=-db[row,k]/(db[row,k+1]-db[row,k]);pm.append(180+ph[row,k]+u*(ph[row,k+1]-ph[row,k]));fc.append(np.exp(np.log(f[k])+u*np.log(f[k+1]/f[k])))
 if len(pm)==len(corners) and min(pm)>=45 and max(fc)<=27000:
  results.append(dict(kp=kp,ki=ki,fz=fz,fh=fh,minPM=min(pm),maxfc=max(fc),minfc=min(fc)))
results.sort(key=lambda r:-r['minfc'])
print(json.dumps(results[:15],indent=2));Path('design-history/02-power-stage-and-control-screen/results/compensator_candidates.json').write_text(json.dumps(results))
