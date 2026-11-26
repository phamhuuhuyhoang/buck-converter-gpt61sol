# Manufacturer qualification register

The register lists two independent manufacturer candidates where known and explicitly leaves unresolved ordering codes open. It is not a production BOM or an approved-vendor list. No row is fully qualified; family names and TBDs do not satisfy the user's final two-manufacturer-per-component requirement.

Exact ordering codes, number of placements, footprint variants, controller-dependent values, environmental ratings, component stress, life and sourcing evidence must be tied to every actual schematic reference before release. A second distributor for the same manufacturer's die does not count. Different inductance, pinout or controller architecture requires a separately verified implementation. Drawing-controlled mechanical parts need two independent manufacturers qualified to the same released drawing.

Magnetic, controller, shunt and precision-divider source PDFs are linked in design-history/03-pre-placement-validation/worst_case_analysis.md; FET sources are in design-history/03-pre-placement-validation/inputs.json. Other listed families are leads for qualification, with no value/rating/interchangeability claim. Do not purchase from this register.
