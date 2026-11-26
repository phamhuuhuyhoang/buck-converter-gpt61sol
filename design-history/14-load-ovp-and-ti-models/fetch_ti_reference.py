"""Fetch TI's unmodified encrypted LM5143 reference, not an LM5143A-Q1 model.

The public archive and model hashes are pinned; changes require review. Vendor
content remains local/ignored. This helper does not decrypt or translate it.
"""
from pathlib import Path
import hashlib,json,re,urllib.request,zipfile,io
R=Path(__file__).resolve().parents[2];D=R/'design-history/14-load-ovp-and-ti-models/vendor';O=R/'design-history/14-load-ovp-and-ti-models/results'
D.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
url='https://www.ti.com/lit/zip/snvmca3'
data=urllib.request.urlopen(url,timeout=30).read()
archive_sha=hashlib.sha256(data).hexdigest()
assert archive_sha=='37f57d5ee18b7ff012defb1597bfdca3fb02352b99efc75da8af091421536770','TI archive changed; review before use'
with zipfile.ZipFile(io.BytesIO(data)) as z:
    path='LM5143_PSPICE_TRANS/LM5143_TRANS.LIB';blob=z.read(path)
    (D/'LM5143_TRANS.LIB').write_bytes(blob)
    sig=z.read('LM5143_PSPICE_TRANS/LM5143_TRANS.LIBsig')
    (D/'LM5143_TRANS.LIBsig').write_bytes(sig)
    (D/'SNVMCA3.zip').write_bytes(data)
    pdf=z.read('LM5143_PSPICE_TRANS/LM5143_PSPICETransientModel_FeaturesandLimitations.pdf')
    (D/'LM5143_model_features.pdf').write_bytes(pdf)
text=blob.decode('latin1');h=text.split('$CDNENCSTART',1)[0]
m=re.search(r'\.SUBCKT\s+LM5143_TRANS\s+(.+?)PARAMS:',h,re.S|re.I)
assert m and '**$ENCRYPTED_LIB' in h
ports=m[1].replace('\r',' ').replace('\n',' ').replace('+',' ').split();assert len(ports)==41
record=dict(model_name='LM5143_TRANS',model_part='LM5143',model_release='02MAR2022,Final1.00',
            target_board_controller='LM5143A-Q1 / LM5143QRHARQ1',same_exact_part_as_board=False,
            source_url=url,archive_sha256=archive_sha,model_sha256=hashlib.sha256(blob).hexdigest(),
            model_bytes=len(blob),simulator_declared_by_vendor='PSpice17.4',encrypted=True,
            signature_sha256=hashlib.sha256(sig).hexdigest(),
            interface_ports=ports,
            limitations=['Header excludes operating/shutdown currents and temperature dependence.',
                         'Header lists external-clock synchronization as modeled and also lists Sync as unmodeled. Clarification/clock-edge validation is required; do not assume six-phase synchronization works.',
                         'Internal ground pins are tied to0V. This model cannot validate physical ground-reference offsets.',
                         'Vendor parameterMODE controls startup/accelerated initialization; it is distinct from the physical MODE pin.',
                         'This LM5143 model is a family reference only; no TI approval of equivalence toLM5143A-Q1 has been obtained.'],
            exact_LM5143A_Q1_model_verified=False,
            exact_part_public_product_page='https://www.ti.com/product/LM5143A-Q1',
            exact_part_model_search_result='No downloadable transient model found in the exact-part public page inspected; this is not proof that TI cannot supply one.',
            local_model='design-history/14-load-ovp-and-ti-models/vendor/LM5143_TRANS.LIB',redistributed_in_git=False)
(O/'ti_model_provenance.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k not in ['interface_ports','limitations']},indent=2))
