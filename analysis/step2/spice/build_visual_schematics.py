#!/usr/bin/env python3
"""Build .asc files through the LTspice MCP geometry-aware tools, never by writing ASC text.
Run with the Python environment that contains the installed ltspice-mcp/MCP SDK.
A separate stdio editor session supplies the installed vendor symbol path without
changing the desktop connector configuration or its approved file permissions.
"""
import argparse,asyncio,json,os,shutil
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT=Path(__file__).resolve().parent

def plan(direction):
    p0,p1,i0=(200,1800,32) if direction=='up' else (1800,200,288)
    parts=[]
    def part(ref,sym,x,y,val,rot='R0',attributes=None):
        parts.append(dict(op='add_component',reference=ref,symbol=sym,x=x,y=y,value=val,rotation=rot,attributes=attributes))
    # Row 1: reference and buffered mathematical feedback lead.
    part('Vref','voltage',160,240,'6.25')
    part('Berror','bv',600,240,'V=V(ref)-V(out)')
    part('Rlead','res',728,272,'1','R270')
    part('Clead','cap',944,256,'7.639437268411u',attributes={'SpiceLine':'IC=0'})
    part('Blead','bv',1280,240,'V=leadf(V(err),V(filt))')
    # Row 2: integrator and high frequency compensation pole.
    part('Bint','bi',160,672,'I=aw(V(fcmd),V(lead))','R180')
    part('Cint','cap',400,592,'1',attributes={'SpiceLine':'IC={I0}'})
    part('Rleak','res',624,576,'1T')
    part('Braw','bv',1000,576,'V=V(int)+{KP}*V(lead)')
    part('Rcomp','res',1336,608,'1','R270')
    part('Ccomp','cap',1600,592,'63.66197723676u',attributes={'SpiceLine':'IC={I0}'})
    # Row 3: command clamp and two isolated actuator poles.
    part('Bcmd','bv',160,944,'V=limit(V(fcmd),0,420)')
    part('Rlag','res',536,976,'1','R270')
    part('Clag','cap',800,960,'2u',attributes={'SpiceLine':'IC={I0}'})
    part('Binnerdrive','bv',1200,944,'V=V(lag)')
    part('Rinner','res',1512,976,'1','R270')
    part('Cinner','cap',1792,960,'6.366197723676u',attributes={'SpiceLine':'IC={I0}'})
    # Row 4: averaged current injection, physical output C/ESR, ideal CPL.
    part('Bstage','bi',160,1456,'I=V(cur)','R180')
    part('Resr','res',536,1392,'250u','R270')
    part('Cout','cap',800,1376,'100m',attributes={'SpiceLine':'IC=6.25'})
    part('Rreference','res',1088,1360,'1G')
    part('Bload','bi',1280,1376,'I=V(pcmd)/V(out)')
    part('Vpower','voltage',1824,1360,'PWL(0 {P0} 200u {P0} {TEND} {P1} 1m {P1})')
    grounds=['Vref.-','Berror.-','Clead.B','Blead.-','Bint.+','Cint.B','Rleak.B','Braw.-','Ccomp.B','Bcmd.-','Clag.B','Binnerdrive.-','Cinner.B','Bstage.+','Cout.B','Rreference.B','Bload.-','Vpower.-']
    labels={'ref':'Vref.+','err':'Berror.+','filt':'Clead.A','lead':'Blead.+','int':'Cint.A','rcmd':'Braw.+','fcmd':'Ccomp.A','cmd':'Bcmd.+','lag':'Clag.A','innerdrive':'Binnerdrive.+','cur':'Cinner.A','out':'Bstage.-','cap':'Cout.A','pcmd':'Vpower.+'}
    links=[('Berror.+','Rlead.A'),('Rlead.B','Clead.A'),('Bint.-','Cint.A'),('Cint.A','Rleak.A'),('Braw.+','Rcomp.A'),('Rcomp.B','Ccomp.A'),('Bcmd.+','Rlag.A'),('Rlag.B','Clag.A'),('Binnerdrive.+','Rinner.A'),('Rinner.B','Cinner.A'),('Bstage.-','Resr.A'),('Resr.B','Cout.A'),('Cout.A','Rreference.A')]
    ops=[dict(op='add_net_label',net='0',pin=pin) for pin in grounds]
    stubs={'filt':(960,240),'int':(416,576),'fcmd':(1616,576),'lag':(816,944),'cur':(1808,944),'cap':(816,1360)}
    ops += [dict(op='add_net_label',net=net,x=stubs[net][0],y=stubs[net][1]) if net in stubs else dict(op='add_net_label',net=net,pin=pin) for net,pin in labels.items()]
    ops += [dict(op='connect',from_pin=a,to_pin=b) for a,b in links]
    ops += [dict(op='connect',from_pin='net:'+net,to_pin=labels[net]) for net in stubs]
    ops += [dict(op='connect',from_pin='Bstage.-',to_pin='Bload.+',waypoints=[dict(x=160,y=1312),dict(x=1280,y=1312)])]
    comments=[
      (64,16,3,f'2 kW BUCK | AVERAGED CURRENT-LOOP MODEL | {p0} -> {p1} W'),
      (64,64,2,'VISUAL TESTBENCH - not a switching circuit or a vendor controller implementation.'),
      (64,96,2,'Behavioral expressions read named nodes. For control signals: 1 V represents 1 A; pcmd: 1 V represents 1 W.'),
      (64,160,2,'1  REFERENCE / VOLTAGE ERROR / FEEDBACK LEAD'),
      (1024,160,2,'Lead: zero 2 kHz / pole 20.833 kHz'),
      (64,400,2,'Berror reads ref and out; Blead reads err and filt. These are mathematical input references.'),
      (64,496,2,'2  PI INTEGRATOR / ANTI-WINDUP / COMPENSATOR ROLL-OFF'),
      (1024,496,2,'Braw = integral + Kp x lead; Rcomp/Ccomp pole = 2.5 kHz'),
      (64,752,2,'Cint = 1 F is a normalized integrator, not a physical output capacitor. Rleak = numerical reference.'),
      (64,864,2,'3  CURRENT COMMAND CLAMP / BUFFERED AGGREGATE ACTUATOR'),
      (64,1120,2,'Command limit: 0...420 A. Rlag/Clag: 2 us lag. Binnerdrive isolates the 25 kHz current-loop pole.'),
      (64,1216,2,'4  AVERAGED CURRENT INJECTION / OUTPUT BANK / CONSTANT-POWER LOAD'),
      (1744,1248,2,'Power command: 200 us start / 73.143 us ramp'),
      (64,1536,2,'Only Cout = 100 mF and Resr = 250 uohm represent the output bank. Rreference is a numerical 1 Gohm anchor.'),
      (64,1568,2,'Ideal CPL: I = P/V. No load-slew limiter, startup/UVLO, input-source model, ripple, individual phases or switching losses.'),
      (64,1600,2,'Context: 8-phase / 300 kHz / 1.3 uH study. Inspect V(out), V(cur), V(cmd) and V(pcmd).'),
      (64,1680,2,'MODEL PARAMETERS / EQUATIONS'),(1632,1680,2,'TRANSIENT ANALYSIS / MEASUREMENTS')]
    ops += [dict(op='add_directive',instruction=t,kind='comment',x=x,y=y,size=size) for x,y,size,t in comments]
    directives=[
      (64,1744,'.param KP=2500 KI=30Meg RATIO=10.416666666667'),
      (64,1792,f'.param P0={p0} P1={p1} I0={i0} TEND=273.142857142857u'),
      (64,1840,'.func leadf(a,b) {RATIO*a+(1-RATIO)*b}'),
      (64,1888,'.func aw(x,e) {if(x>420,min(0,KI*e),if(x<0,max(0,KI*e),KI*e))}'),
      (64,1968,'.ic V(out)=6.25 V(cap)=6.25 V(cur)={I0} V(lag)={I0} V(int)={I0} V(filt)=0 V(fcmd)={I0}'),
      (64,2048,'.options plotwinsize=0 reltol=1e-7 abstol=1n vntol=1n'),
      (1632,1744,'.tran 0 1m 0 100n uic'),
      (1632,1792,'.save V(out) V(cur) V(pcmd) V(int) V(cmd)'),
      (1632,1840,'.meas tran vmin MIN V(out) FROM 200u TO 1m'),
      (1632,1888,'.meas tran vmax MAX V(out) FROM 200u TO 1m'),
      (1632,1936,'.meas tran vend FIND V(out) AT=1m')]
    ops += [dict(op='add_directive',instruction=t,x=x,y=y,size=2) for x,y,t in directives]
    return parts,ops

async def build(args):
    env=os.environ.copy();env['LTSPICE_MCP_SYMBOL_PATHS']=args.symbol_path
    params=StdioServerParameters(command=args.server,args=['--config',args.config],env=env)
    records={}
    with (ROOT/'visual_build.log').open('w') as log:
      async with stdio_client(params,errlog=log) as (read,write):
       async with ClientSession(read,write) as session:
        await session.initialize()
        async def call(name,arguments):
            result=await session.call_tool(name,arguments)
            payload=result.structuredContent
            if payload is None:
                content='\n'.join(c.text for c in result.content if c.type=='text')
                try:payload=json.loads(content)
                except json.JSONDecodeError:payload={'text':content}
            if result.isError:raise RuntimeError(f'{name}: {payload}')
            return payload
        for sym in ['bv','bi','res','cap','voltage']:
            info=await call('symbol_info',dict(symbol=sym,format='json'))
            if not info.get('pins'):raise RuntimeError(f'Cannot resolve {sym}: {info}')
        for direction in ['up','down']:
            path=str(ROOT/f'aggregate_{direction}.asc')
            made=await call('create_schematic',dict(name=path[:-4],width=3000,height=2240,overwrite=args.overwrite,format='json'))
            parts,ops=plan(direction)
            placed=await call('apply_schematic_ops',dict(path=path,ops=parts,format='json'))
            if placed.get('failed_count'):raise RuntimeError(placed)
            wired=await call('apply_schematic_ops',dict(path=path,ops=ops,format='json'))
            if wired.get('failed_count'):raise RuntimeError(wired)
            valid=await call('validate_netlist',dict(path=path,format='json'))
            records[direction]={'path':made['path'],'component_count':len(parts),'unwired_placement_warning_count':len(placed.get('validation_warnings',[])),'wiring_warnings':wired.get('validation_warnings',[]),'validation':valid}
            print(direction,json.dumps(records[direction]),flush=True)
    (ROOT.parent/'results/visual_schematic_build.json').write_text(json.dumps(records,indent=2)+'\n')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--server',default=shutil.which('ltspice-mcp') or 'ltspice-mcp')
    ap.add_argument('--config',default=str(Path.home()/'Documents/LTspice/ltspice-mcp.toml'))
    ap.add_argument('--symbol-path',default='/Applications/LTspice.app/Contents/SharedSupport/ltspice/support/ltspice/drive_c/users/crossover/AppData/Local/LTspice/lib/sym')
    ap.add_argument('--overwrite',action='store_true')
    asyncio.run(build(ap.parse_args()))
