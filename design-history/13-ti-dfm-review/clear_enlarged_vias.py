"""Clear four routes displaced by the evaluated via-land enlargement.

Uses the established native-shape octilinear clearance router. Original endpoints,
layer, width and net are retained; locked paths and via centres cannot move.
"""
import hashlib, json, runpy, sys
from pathlib import Path
import pcbnew as p
R = Path(__file__).resolve().parents[2]
board, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
sys.argv = ['route_45.py', str(board), str(out), '--helpers-only']
g = runpy.run_path(str(R / 'design-history/11-strict-45-routing/route_45.py'))
b = g['b']
targets = ['a7c8a65b-3ae4-4ff4-9928-4e9ea55599a6',
           '8a5d205d-91e2-447b-a04e-4c2d76932709',
           'a3e6fb5d-4ce0-45fa-9a1d-f9e2ad1b5aa0',
           'c357a70e-3882-4dd9-a6db-1c509bebdc3a']
retained, changes = [], []
for uid in targets:
    t = g['byid'][uid]
    assert not t.IsLocked() and not isinstance(t, p.PCB_VIA)
    v, w = g['pt'](t.GetStart()), g['pt'](t.GetEnd())
    path = g['direct'](v, w, t)
    if path is None:
        for step, margin in [(25000, 500000), (25000, 1500000), (10000, 1000000)]:
            path = g['astar'](v, w, t, step, margin, limit=60000)
            if path is not None:
                break
    assert path is not None, ('No clearance-safe replacement', uid)
    retained.append(t)
    b.Remove(t)
    g['removed'].add(uid)
    new = []
    for v1, v2 in zip(path, path[1:]):
        n = p.PCB_TRACK(b)
        n.SetStart(g['vxy'](v1)); n.SetEnd(g['vxy'](v2))
        n.SetLayer(t.GetLayer()); n.SetWidth(t.GetWidth()); n.SetNetCode(t.GetNetCode())
        b.Add(n); g['insert'](n); new.append(g['uid'](n))
    changes.append(dict(original_uuid=uid, net=t.GetNetname(), layer=b.GetLayerName(t.GetLayer()),
                        original_endpoints_nm=[v,w], width_nm=t.GetWidth(),
                        replacement_uuids=new, polyline_mm=[g['mm'](q) for q in path]))
for z in b.Zones():
    z.CacheBoundingBox(); z.UnFill()
b.BuildConnectivity(); p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(str(board), b)
(out / 'via_clearance_routes.json').write_text(json.dumps(dict(changes=changes,
    board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),
    native_DRC_and_extended_geometry_required=True), indent=2)+'\n')
print('Replaced four routes; original endpoints, layers, nets and widths retained.')
