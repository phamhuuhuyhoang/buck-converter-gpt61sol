"""Render the rear probe map from the measured KiCad placement CSV."""
from collections import Counter
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

here = Path(__file__).resolve().parent
with (here/'probe_access.csv').open() as f:
    rows = list(csv.DictReader(f))
locations = [(float(r['x_mm']),float(r['y_mm'])) for r in rows]
fig, ax = plt.subplots(figsize=(15,6.4), layout='constrained')
fig.set_facecolor('#f6f8fb')
ax.set_facecolor('#ffffff')
ax.set_xlim(200,0)
ax.set_ylim(115,38)
ax.set_aspect('equal')
ax.grid(color='#dae2eb', alpha=.45)
ax.set_xlabel('KiCad X (mm), mirrored for the rear view')
ax.set_ylabel('KiCad Y (mm)')
fig.suptitle('LTC3890 protection · rear probe map',fontweight='bold',fontsize=18)
ax.set_title(f'{len(rows)} rear probe pads    |    Front-side heatsink    |    Probe normal to B.Cu',fontsize=11)

colors = {'Bias / reset':'#306795','Control / analog':'#238067',
          'Local VIN / EXTVCC':'#a34e10','Buffered phase current':'#7546a0',
          'Kelvin shunt pair':'#95294e'}
markers = dict(zip(colors,('o','s','D','^','v')))

for x1,y1,x2,y2,text in (
    (4,57,14,67,'JIN1'), (4,75,14,85,'JIN2'), (177,65,191,81,'JCTRL1')):
    ax.add_patch(Rectangle((x1,y1),x2-x1,y2-y1,facecolor='#e9eef4',
                           edgecolor='#9fadc0',lw=1,zorder=1))
    ax.text((x1+x2)/2,(y1+y2)/2,text,ha='center',va='center',
            color='#2c4861',fontsize=9,fontweight='bold',zorder=2)

used = []
def overlap(a,b):
    return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
counts = Counter()
for row,(x,y) in zip(rows,locations):
    num = int(row['reference'][2:])
    group = ('Kelvin shunt pair' if num>=151 else 'Buffered phase current' if num>=141 else
             'Local VIN / EXTVCC' if num>=133 else 'Control / analog' if num>=109 else 'Bias / reset')
    counts[group] += 1
    color = colors[group]
    ax.scatter(x,y,s=31,marker=markers[group],color=color,edgecolors='white',linewidths=.5,zorder=4)
    options=[]
    for dx,dy in ((0,-2.7),(0,2.7),(3,0),(-3,0),(3,-2.7),(-3,-2.7),
                  (3,2.7),(-3,2.7),(0,-4.3),(0,4.3),(5,1),(-5,-1),(5,-3),(-5,3)):
        q=(x+dx-2.45,y+dy-1.0,x+dx+2.45,y+dy+1.0)
        score = .08*(dx*dx+dy*dy)
        score += 10*sum(overlap(q,p) for p in used)
        score += 11*sum(overlap(q,(a-.5,b-.5,a+.5,b+.5)) for a,b in locations)
        score += 18*any(overlap(q,b) for b in [(4,57,14,67),(4,75,14,85),(177,65,191,81)])
        options.append((score,dx,dy,q))
    _,dx,dy,q=min(options)
    used.append(q)
    ax.plot((x,x+dx),(y,y+dy),lw=.4,color=color,alpha=.7,zorder=3)
    ax.text(x+dx,y+dy,str(num),ha='center',va='center',color=color,fontsize=7.7,zorder=5,
            bbox={'facecolor':'white','edgecolor':'none','alpha':.86,'pad':.32})

keys = [Line2D([],[],marker=markers[k],color=colors[k],linestyle='none',
               label=f'{k} ({counts[k]})',markersize=6) for k in colors]
ax.legend(handles=keys, loc='lower center', bbox_to_anchor=(.5,-.23), ncol=5,
          frameon=False,fontsize=9)
fig.savefig(here/'probe_access_rear.png',dpi=170,facecolor=fig.get_facecolor())
