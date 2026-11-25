"""Package current verified sources/CAM/reports with SHA-256 identities.
The name, README and release register explicitly prevent a fabrication claim.
"""
from pathlib import Path
import hashlib,json,shutil,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=R/'manufacturing/dfm_review'
def copy(rel,dest=None):
    src=R/rel; target=D/(dest or rel)
    target.parent.mkdir(parents=True,exist_ok=True)
    if src.is_dir():shutil.copytree(src,target,dirs_exist_ok=True)
    else:shutil.copyfile(src,target)
release=json.loads((R/'analysis/step13/results/release_readiness.json').read_text())
assert release['release']=='HOLD' and not release['fabrication_ready']
for suffix in ['kicad_pro','kicad_pcb','kicad_sch','kicad_dru','net','pdf']:
    copy('kicad/layout_review/buck_integrated.'+suffix)
for name in ['controllers.kicad_sch','clock_reset.kicad_sch','aux_bias.kicad_sch','bulk_interfaces.kicad_sch','Selected.kicad_sym','sym-lib-table','fp-lib-table','Review.pretty','Review.3dshapes','review_bom.csv','working_parts.csv','package_audit.csv','review_body_envelopes.json','footprint_map.json']:
    copy('kicad/layout_review/'+name)
for name in ['layout_top.pdf','layout_bottom.pdf','layout_copper_layers.pdf','layout_top.png','layout_bottom.png','placement_3d.png']:
    copy('kicad/layout_review/'+name,'drawings/'+name)
for rel in ['docs/current_worst_case_analysis.md','docs/requirements.md','docs/requirements.json','docs/step13/fabrication_review.md','docs/step12/feedback_and_electrical_readiness.md','docs/step6/layout_review.md','docs/step9/layout_rework.md','docs/step5/controller_integration.md','analysis/step4/results/selection.json','analysis/step5/results/transient_screen.json','analysis/step5/results/implementation_calcs.json','analysis/step12/results/feedback_analysis.json','analysis/step12/results/feedback_verification.json','analysis/step12/results/electrical_readiness.json','analysis/step11/results/verification.json','analysis/step11/results/full','analysis/step13/results','analysis/step13/spice/local_energy_hs_short.cir']:
    copy(rel)
copy('kicad/layout_review/review_bom.csv','assembly/BOM_UNQUALIFIED.csv')
copy('analysis/step13/README_NOT_FOR_FAB.md','README_NOT_FOR_FAB.md')
copy('analysis/step13/FABRICATION_REVIEW_NOTES.md','FABRICATION_REVIEW_NOTES.md')
if (R/'analysis/step14/results/verification.json').is_file():
    for rel in ['docs/step14/load_ovp_and_vendor_controller.md','analysis/step14/results','analysis/step14/README.md','analysis/step14/record_load_interface.py','analysis/step14/fetch_ti_reference.py','analysis/step14/build_vendor_bench.py','analysis/step14/build_load_faults.py','analysis/step14/check_results.py']:
        copy(rel)
    for src in (R/'analysis/step14/spice').glob('*'):
        if src.suffix in ['.cir','.inc']:copy(str(src.relative_to(R)))
# Records bind all exported content to the exact design/settings used, including
# the user's local project-settings snapshot. Do not stage the original .pro.
source_files=['kicad/layout_review/buck_integrated.kicad_pcb','kicad/layout_review/buck_integrated.kicad_pro','kicad/layout_review/buck_integrated.kicad_dru']+[str(p.relative_to(R)) for p in (R/'kicad/layout_review').glob('*.kicad_sch')]
source_hashes={f:hashlib.sha256((R/f).read_bytes()).hexdigest() for f in sorted(source_files)}
manifest=dict(scope='UNRELEASED DFM REVIEW ONLY',release='HOLD',fabrication_ready=False,
    source_base_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
    source_hashes=source_hashes,
    project_settings_snapshot_note='Uses the current local .kicad_pro settings. Original user-edited project settings are preserved and not staged by this work.',
    approved_material_stackup=False,approved_procurement_BOM=False,
    source_PCB_sha256=release['board_sha256'])
files=sorted(p for p in D.rglob('*') if p.is_file() and p.name not in ['SHA256SUMS.txt','package_manifest.json'])
manifest['files']={str(p.relative_to(D)):dict(size_bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files}
(D/'package_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
files.append(D/'package_manifest.json')
(D/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(D))+'\n' for p in sorted(files)))
archive=R/'manufacturing/buck_2kw_DFM_REVIEW_NOT_FOR_FAB.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(D.rglob('*')):
        if p.is_file():z.write(p,Path('DFM_REVIEW_NOT_FOR_FAB')/p.relative_to(D))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
for p in files:assert p.is_file()
record=dict(archive=str(archive.relative_to(R)),size_bytes=archive.stat().st_size,sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),content_files=len(files)+1,source_PCB_sha256=release['board_sha256'],release='HOLD',zip_integrity_pass=True)
(R/'analysis/step13/package_result.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
