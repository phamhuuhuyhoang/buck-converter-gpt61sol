from pathlib import Path
import csv,json
R=Path(__file__).resolve().parent
rows=list(csv.DictReader((R/'working_parts.csv').open()))
with (R/'review_bom.csv').open('w',newline='')as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['reference','value','review_footprint','manufacturer_A','MPN_A','primary_status','candidate_manufacturer_B','candidate_MPN_B','alternate_status','procurement_release'])
 for r in rows:
  ref=r['reference'];ma=r['manufacturer'];mb='';mpnb='TBD'
  if ref.startswith('Q'):mb='Infineon'
  elif ref.startswith(('RSA','RSB')):mb='Vishay'
  elif ref.startswith('L'):
   ma=ma or'Coilcraft candidate';mb='Coilcraft'if ma.startswith('Wurth')else'Wurth Elektronik'
  elif ref.startswith('U'):
   mb='Nexperia'if ref in ['U10','U11','U12','U13','U15','U16']else'Analog Devices'
  elif ref.startswith('C'):
   ma=ma or'Murata candidate';mb='Panasonic'if ref.startswith('COUT')else'Rubycon'if ref.startswith('CIBULK')else'TDK'
  elif ref.startswith('R'):ma=ma or'Vishay candidate';mb='Yageo'
  elif ref.startswith('D'):ma='Nexperia candidate';mb='Diodes Incorporated'
  elif ref=='X1':mb='SiTime'
  elif ref=='JCTRL1':ma='Samtec candidate';mb='Harwin'
  elif ref.startswith('J'):ma='PCB landing-pad feature';mb='Actual connector/hardware manufacturers TBD';mpnb='NOT SELECTED'
  w.writerow([ref,r['value'],r['footprint'],ma,r['mpn']or'TBD','UNQUALIFIED EXACT PRIMARY'if r['mpn']and'TBD'not in r['mpn']else'EXACT PRIMARY MISSING / PROVISIONAL',mb,mpnb,'NOT QUALIFIED; variant/pin/land-pattern validation required','HOLD'])
rows=[
 ['TI_Q5B_5x6','QH1..6;QLA/B1..6','1,2,3=S;4=G;5..8=D','TI Q5B recommended PCB pattern p9','https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf','Pattern reflected180deg; large drain sharespad5; review paste windows','NO assembler/paste/hot-current qualification'],
 ['TI_RHA0040N','U1..3','1..40;EP41','TI4226650/A RHA0040N EP3.3mm','https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf','0.5mm pitch;0.6x0.25mm peripheral lands;3.3mm exposed pad','Conventional tented through-vias outside all solder lands; paste/thermal/driver-loop audit open'],
 ['TI_RPE0009B','U20','1..9 inclGND9','TI4227033/B RPE0009B','https://www.ti.com/lit/ds/symlink/lmr36506.pdf','Split same-number lands approximate cornerL geometry','Independent assembler/library check open'],
 ['WE_HCFT_2520_74437625200122','L1..6','1,2','Wurth2520 source drawing','https://www.we-online.com/components/products/datasheet/74437625200122.pdf','15.5x10.8mm stagger;REVIEW6mm round holes instead of source5x4.2mm rectangles','NOT manufacturer recommended hole shape; approval/current/plating audit required'],
 ['CSS2H_3920_Kelvin','RSA/B1..6','1,2','Bourns3920 pad andsense-point drawing','https://www.bourns.com/docs/product-datasheets/css2h-3920.pdf','4.2x6.2mm current pads at+/-3.4mm; quiet taps are explicit','Precise sense-point and terminal TCR/accuracy not qualified'],
 ['CP_D10_P5_H21p5','COUT1..48;CIBULK1..6','1=positive;2=negative','PSG J20 and provisionalUHW10mm envelope','https://www.chemi-con.co.jp/products/relatedfiles/capacitor/catalog/PSGLL-e.PDF','Dmax10.5mm,Lmax21.5mm,pitch5mm,drill0.9mm','Primary capacitor polarity/dimensions reviewed; second source and lead-form tolerances open'],
 ['Collector_M5','JIN1/2;JOUTP/N1/2','1','Custom review proposal','CUSTOM','12mm copper landing;5.5mm finished hole','No selected rated connector/lug/busbar/fastener or torque/contact resistance proof'],
 ['Aux_L_6x6_PROVISIONAL','LAUX1','1,2','Unselected envelope','TBD','6x6mm body,pads+/-2.5mm','NO EXACT PART / FOOTPRINT APPROVAL']]
with (R/'package_audit.csv').open('w',newline='')as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['footprint','references','logical_pins','source_drawing','source_URL','review_geometry','open_qualification']);w.writerows(rows)
(R/'bom_coverage.json').write_text(json.dumps({'electrical_schematic_items':len(list(csv.DictReader((R/'working_parts.csv').open()))),'approved_independent_manufacturer_pairs':0,'purchasable_qualified_BOM':False,'note':'ManufacturerB entries are gap-tracking candidates, not approved alternates. Exact primary values/MPNs also remain missing for many lines; connector landingpads are PCBfeatures, actual fitted powerhardware not selected.'},indent=2)+'\n')
print('Review BOM and8package audit rows saved')
