"""Give U2's lower-right thermal via an explicit inner-layer tie; native DRC required."""
from pathlib import Path
exec(compile((Path(__file__).parent/'route_components.py').read_text().split('for rec in sorted')[0],str(Path(__file__).parent/'route_components.py'),'exec'))
net=nets['PGND'];n=net.GetNetCode();starts={(*grid((100.95,71.95)),l)for l in range(1,7)if free(l,*grid((100.95,71.95)),n)};goals={(*grid((100.95,68.05)),l)for l in range(1,7)if free(l,*grid((100.95,68.05)),n)}
path,visited=search(starts,goals,n);start=last=path[0];direction=None
for v in path[1:]:
 d=(v[0]-last[0],v[1]-last[1],v[2]-last[2])
 if v[2]!=last[2]:seg(net,world(start),world(last),last[2]);via(net,world(last));start=v;direction=None
 elif d!=direction:seg(net,world(start),world(last),last[2]);start=last;direction=d
 last=v
seg(net,world(start),world(last),last[2])
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b);print('Thermal tie nodes',visited)
