"""Evaluate a conventional drill/annulus ECO on a copy before adopting it.

This changes ONLY the thirteen 0.20/0.45 mm vias to 0.25/0.55 mm.
Positions, endpoints, net assignments, tracks and component lands stay fixed.
The independent native/extended DRC must pass before the copy is adopted.
"""
import collections, hashlib, json, subprocess, sys
from pathlib import Path
import pcbnew as p

R = Path(__file__).resolve().parents[2]
src = R / 'design-history/kicad/layout_review/buck_integrated.kicad_pcb'
dest = Path(sys.argv[1])
out = R / 'design-history/13-ti-dfm-review/results'
out.mkdir(parents=True, exist_ok=True)
b = p.LoadBoard(str(src))
before = hashlib.sha256(src.read_bytes()).hexdigest()
assert before == 'a375db059a68242496e78332e9ec4d1287f1b4fed512d60bf2cab31364830f8c', 'ECO baseline changed; review it first'
edits = []
for t in b.GetTracks():
    if not isinstance(t, p.PCB_VIA) or t.GetDrillValue() != p.FromMM(.2):
        continue
    assert t.GetWidth(p.F_Cu) == p.FromMM(.45)
    assert t.GetViaType() == p.VIATYPE_THROUGH
    edits.append(dict(uuid=t.m_Uuid.AsString(), net=t.GetNetname(),
                      x_nm=t.GetPosition().x, y_nm=t.GetPosition().y,
                      old_drill_mm=.2, old_diameter_mm=.45,
                      new_drill_mm=.25, new_diameter_mm=.55))
    t.SetDrill(p.FromMM(.25))
    t.SetWidth(p.FromMM(.55))
assert len(edits) == 13
for z in b.Zones():
    z.CacheBoundingBox()
    z.UnFill()
b.BuildConnectivity()
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(str(dest), b)
# Compare native serialized blocks. Only designated vias and zone fills may change.
def blocks(text, name):
    lines = text.splitlines(True)
    result = []
    for i, line in enumerate(lines):
        if line.startswith('\t(' + name + '\n'):
            j = i + 1
            while j < len(lines) and lines[j] != '\t)\n':
                j += 1
            assert j < len(lines)
            result.append(''.join(lines[i:j+1]))
    return result
a, c = src.read_text(), dest.read_text()
for name in ['footprint', 'segment', 'arc', 'gr_line', 'gr_arc', 'gr_rect', 'gr_text']:
    assert blocks(a, name) == blocks(c, name), name + ' unexpectedly changed'
old = blocks(a, 'via')
new = blocks(c, 'via')
assert len(old) == len(new) == 480
changed = [(aa, bb) for aa, bb in zip(old, new) if aa != bb]
assert len(changed) == 13
for aa, bb in changed:
    assert aa.replace('(size 0.45)', '(size 0.55)').replace('(drill 0.2)', '(drill 0.25)') == bb
record = dict(baseline_commit='bdfec1b', source_board=str(src.relative_to(R)),
              baseline_sha256=before, candidate_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
              candidate_path=str(dest), changes=edits,
              footprints_tracks_outline_unchanged=True,
              all_via_centres_nets_layers_and_process_flags_unchanged=True,
              nominal_maximum_via_aspect_ratio_before=10,
              nominal_maximum_via_aspect_ratio_after=8,
              changed_via_nominal_annulus_before_mm=.125,
              changed_via_nominal_annulus_after_mm=.15,
              fabricator='PCBWay published conventional-process capability comparison; not an accepted order or stackup',
              limits='Finished-hole versus tool diameter, plating, thickness tolerance and annular registration require fabricator confirmation. No current-capacity or electrical qualification is implied.')
(out / 'via_drill_eco.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps({k: v for k, v in record.items() if k != 'changes'}, indent=2))
