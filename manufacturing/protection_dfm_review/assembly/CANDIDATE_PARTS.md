# Protection-revision component qualification

The [KiCad export](BOM_FOR_REVIEW.csv) records existing design choices. Work through the [reference-level gap groups](BOM_GAPS.csv) before issuing purchase data. The [manual assembly list](manual_assembly_review.csv) separates the fitted items whose references are absent from the SMT file.

| Reference | Verified candidate or procurement dependency |
| --- | --- |
| LAUX1 | Coilcraft XAL6060-223MEC is the primary review candidate for the existing Coilcraft land pattern. It is 22 µH ±20% with typical 5.6 A at 30% inductance drop. Bourns SRP6060FA-220M is an independent electrical alternate. Confirm its dimensional overlay and the hot startup margin before assigning it to the same footprint. |
| JCTRL1 | Samtec TSW-105-07-G-D is a 2.54 mm through-hole dual-row 10-pin candidate. Confirm the mating housing body, correct keying, three-dimensional approach and strain relief. The pin-10-omitted variant would omit the project ground pin. |
| CAUXIN1 | The fitted footprint is 1206 with a 10 µF / 100 V X7R schematic target. A qualified exact part and its effective capacitance are pending. Check the LMR36520 local decoupling against the actual VIN transient and the maker's effective capacitance curves. The TI 5 V, 400 kHz condition uses two 4.7 µF inputs plus a small HF capacitor. A larger or split footprint requires a KiCad ECO and clearance check. |
| CCOMP1 and CCC1 | Confirm orderable capacitance, tolerance and dielectric against the adopted loop response. The 9.4 nF voltage-loop target can also be evaluated as two 4.7 nF capacitors in parallel if a single qualified exact value is unavailable. CCC1 is 22 nF in the current KiCad review BOM. TDK C1608X7R1H223K080AA and the Murata GRM188R71H223KA01 family are candidates. Confirm effective capacitance across bias and temperature. |
| JIN and JOUT collectors | The plated M5 joints, insulated rails and strain-relieving hardware are custom. Issue material, coating, tolerances and joint test criteria with the release assembly drawing. See the mechanical design. |

[Coilcraft XAL6060-223](https://www.coilcraft.com/en-us/products/power/high-voltage-inductors/xal/xal60xx/xal6060-223/) · [Bourns SRP6060FA](https://www.bourns.com/docs/Product-Datasheets/SRP6060FA.pdf) · [Samtec TSW-105-07-G-D](https://www.samtec.com/products/tsw-105-07-g-d) · [TI LMR36520](https://www.ti.com/lit/ds/symlink/lmr36520.pdf)

The output-bank primary is Nippon Chemi-Con APSG160ELL272MJ20S. The 16 V, 2,700 µF, 10 × 20 mm device matches the nominal bank value and body envelope. Forty-eight cans total 129.6 mF. Use the published 8 mΩ maximum individual 100 kHz ESR and its temperature dependence when evaluating the physical bank and its current distribution. An independent alternate is still required. [Nippon Chemi-Con product data](https://www.chemi-con.co.jp/en/products/detail-condenser.php?part_number=APSG160ELL272MJ20S)

The Nexperia PMEG4020ER,115 matches the provisional 40 V, 2 A SOD123W bootstrap symbol family. Confirm pad 1 is the cathode on the assembly documentation and verify measured reverse voltage with the switching fixture. [Nexperia device data](https://assets.nexperia.com/documents/data-sheet/PMEG4020ER.pdf) · [Order code](https://www.nexperia.com/chemical-content/PMEG4020ER.html)

The [candidate assignments](BOM_CANDIDATE_ASSIGNMENTS.csv) map unresolved references to manufacturer-reviewed part families and proposed ordering codes. Codes generated from a family datasheet require orderability confirmation. Confirm circuit-specific ratings and independent alternates before transferring any candidate to the released BOM.

[TDK 22 nF candidate](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X7R1H223K080AA)
