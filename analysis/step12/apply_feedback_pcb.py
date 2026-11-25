"""Mirror the approved value-only ECO to one saved board per pcbnew process."""
from pathlib import Path
import pcbnew as p,json,sys,hashlib,re
board=Path(sys.argv[1]);out=Path(sys.argv[2]);before=board.read_text();b=p.LoadBoard(str(board));new={'RFBT1':'94.2k 0.01%','RFBB1':'10k 0.01%'};old={'RFBT1':'9.417k 0.01%','RFBB1':'1k 0.01%'};rows=[]
for f in b.GetFootprints():
 ref=f.GetReference()
 if ref in new:assert f.GetValue() in [old[ref],new[ref]];rows.append({'reference':ref,'old':f.GetValue(),'new':new[ref]});f.SetValue(new[ref])
assert len(rows)==2;p.SaveBoard(str(board),b)
# Native serializer should change only the two value strings. Verify complete
# copper-root blocks, not merely connectivity or bounding boxes.
def copper_blocks(text):
 masked=re.sub(r'"(?:\\.|[^"\\])*"',lambda m:'_'*len(m[0]),text);depth=0;start=None;blocks=[]
 for i,c in enumerate(masked):
  if c=='(':
   depth+=1
   if depth==2:start=i
  elif c==')':
   if depth==2 and start is not None:
    q=text[start:i+1];kind=re.match(r'\((\S+)',q)[1]
    if kind in ['segment','via','arc','zone','gr_line','gr_arc','gr_poly','gr_rect','gr_circle']:blocks.append(' '.join(q.split()))
   depth-=1
 return sorted(blocks)
assert copper_blocks(before)==copper_blocks(board.read_text()),'Value ECO unexpectedly changed copper/outline geometry'
result={'board':str(board),'changes':rows,'all_copper_zone_via_and_outline_blocks_unchanged':True,'sha256_before':hashlib.sha256(before.encode()).hexdigest(),'sha256_after':hashlib.sha256(board.read_bytes()).hexdigest()};out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
