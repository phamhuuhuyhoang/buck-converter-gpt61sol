# Nominal load OVP and manufacturer-controller transient benches

The manufacturer-controller requirement is **NOT satisfied yet**. Eight
`spice/family_reference_*.cir` files invoke TI's actual encrypted LM5143 macro
through three instances and ideal MOSFET switches. They are unexecuted PSpice
family-reference benches: the physical board uses LM5143A-Q1, equivalence has not
been approved by TI, and LTspice rejects the Cadence-encrypted body. No authored
controller proxy is substituted or relabeled as the manufacturer model.

The successful runs in `results` are **load-model and isolated local-energy
fault studies only**. They implement the user's 7 V rising trip, about 1 µs
interruption, 6.25 V falling reset and an 8 V/1 s OVP-circuit withstand screen.
Their largest local-energy peak is 7.4224 V; they do not demonstrate full-system
fault compliance. The 22 Ω bleeder case is an unplaced engineering hypothesis.

See [the report](load_ovp_and_vendor_controller.md) and
`results/verification.json` for assumptions, measurements and remaining gates.

Rebuild authored decks from the repository root:

```sh
python3 design-history/14-load-ovp-and-ti-models/fetch_ti_reference.py
python3 design-history/14-load-ovp-and-ti-models/build_vendor_bench.py
python3 design-history/14-load-ovp-and-ti-models/check_results.py
```

The fetch helper pins the public TI archive and model hashes. Vendor library,
signature and reference archive are local/ignored and are not redistributed in
Git or the review zip. Do not edit/decrypt the model or use a different file under
its name. A changed vendor archive must be reviewed before updating the pinning.

Run the family-reference `.cir` files only in a compatible PSpice environment,
using `design-history/14-load-ovp-and-ti-models/spice` as working directory. First validate TI's own example
from the archive. Then check the prepared startup, six phase edges, current
sharing, load slew, CPL up/down response and settling. Model parameter `MODE=0`
selects startup behavior and is separate from each IC's physical MODE strap.
Exact-part/coverage approval is still needed before interpreting family results
as LM5143A-Q1 evidence. The model header excludes shutdown current and temperature
dependence and contains conflicting synchronization notes.

The PCB and schematic circuitry were unchanged in this iteration. Production
board native/ERC/geometry checks ran successfully during an optional CAD recheck,
but a native invalid-direction fixture process aborted. That combined rerun is
not reported as a complete PASS; `results/cad_recheck.json` records it, and the
previous complete CAD gate remains attached to the same unchanged PCB hash.
