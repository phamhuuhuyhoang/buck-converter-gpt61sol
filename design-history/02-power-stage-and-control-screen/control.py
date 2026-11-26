#!/usr/bin/env python3
"""Aggregate average-current-loop feasibility with a nonlinear CPL. Not a vendor controller model."""
from pathlib import Path
import json,math,csv
from dataclasses import dataclass,asdict,replace
import numpy as np
from scipy.integrate import solve_ivp
R=Path(__file__).resolve().parent
REQ=json.loads((R.parents[1]/'docs/requirements.json').read_text())

@dataclass
class Case:
    phases:int=8
    fs:float=300e3
    L:float=1.3e-6
    C:float=.1
    esr:float=.00025
    vin:float=22.5
    vref:float=6.25
    inner_Hz:float=25e3
    lag_s:float=2e-6
    Kp:float=2500.
    Ki:float=30e6
    feedback_lead_zero_Hz:float=2000.
    compensator_pole_Hz:float=2500.
    feedback_lead_pole_ratio:float=6.25/.6
    current_limit:float=420.
    phase_R:float=.004
    load_mode:str='ideal_cpl'
    load_tracking_tau_s:float=.25e-6
    reserve_V:float=.015

# Unclipped aggregate actuator: Hi(s)=wi/((s+wi)(1+s*tau)).
# Output impedance of C + ESR loaded by CPL: Z(s)=(1+s*R*C)/(C*s*(1-R*g)-g), g=P/V^2.
def loop(s,c,power,gain=1):
    g=power/c.vref**2;wi=2*math.pi*c.inner_Hz
    Z=(1+s*c.esr*c.C)/(c.C*s*(1-c.esr*g)-g)
    lead=(1+s/(2*math.pi*c.feedback_lead_zero_Hz))/(1+s/(2*math.pi*c.feedback_lead_zero_Hz*c.feedback_lead_pole_ratio)) if c.feedback_lead_zero_Hz else 1
    response=gain*(c.Kp+c.Ki/s)*lead*wi/(s+wi)/(1+s*c.lag_s)*Z
    return response/(1+s/(2*math.pi*c.compensator_pole_Hz)) if c.compensator_pole_Hz else response

def closed_A(c,power,gain=1):
    if c.compensator_pole_Hz:
        A0=closed_A(replace(c,compensator_pole_Hz=0),power,gain)
        n=len(A0);A=np.zeros((n+1,n+1));A[:n,:n]=A0
        wh=2*math.pi*c.compensator_pole_Hz
        A[-1,:n]=A0[3,:]*c.lag_s*wh;A[-1,3]=0;A[-1,-1]=-wh
        A[3,:]=0;A[3,3]=-1/c.lag_s;A[3,-1]=1/c.lag_s
        return A
    # States [total inductor current, capacitor voltage, PI integral, lagged command].
    g=power/c.vref**2;a=1/(1-c.esr*g);b=c.esr*a;wi=2*math.pi*c.inner_Hz
    kp=c.Kp*gain;ki=c.Ki*gain
    if not c.feedback_lead_zero_Hz:
        return np.array([[-wi,0,0,wi],[(1+g*b)/c.C,g*a/c.C,0,0],[-ki*b,-ki*a,0,0],[-kp*b/c.lag_s,-kp*a/c.lag_s,1/c.lag_s,-1/c.lag_s]])
    ratio=c.feedback_lead_pole_ratio;wp=2*math.pi*c.feedback_lead_zero_Hz*ratio
    return np.array([[-wi,0,0,wi,0],[(1+g*b)/c.C,g*a/c.C,0,0,0],
      [-ki*ratio*b,-ki*ratio*a,0,0,ki*(1-ratio)],
      [-kp*ratio*b/c.lag_s,-kp*ratio*a/c.lag_s,1/c.lag_s,-1/c.lag_s,kp*(1-ratio)/c.lag_s],
      [-wp*b,-wp*a,0,0,-wp]])

def linear_metrics(c,power,with_gain_range=False):
    f=np.logspace(0,6.5,2200);w=2*np.pi*f;s=1j*w
    T=loop(s,c,power);db=20*np.log10(abs(T))
    # Explicit physical branch: CPL plant has one open-loop RHP pole; do not infer stability from margins alone.
    g=power/c.vref**2
    phase=(-np.arctan(c.Ki/(c.Kp*w))-np.arctan(w/(2*np.pi*c.inner_Hz))-np.arctan(w*c.lag_s)+np.arctan(w*c.esr*c.C)-np.angle(c.C*s*(1-c.esr*g)-g))*180/np.pi
    if c.feedback_lead_zero_Hz:
        phase+=(np.arctan(w/(2*np.pi*c.feedback_lead_zero_Hz))-np.arctan(w/(2*np.pi*c.feedback_lead_zero_Hz*c.feedback_lead_pole_ratio)))*180/np.pi
    if c.compensator_pole_Hz:phase-=np.arctan(w/(2*np.pi*c.compensator_pole_Hz))*180/np.pi
    crossings=[]
    for k in np.flatnonzero(db[:-1]*db[1:]<0):
        u=-db[k]/(db[k+1]-db[k]);fc=float(np.exp(np.log(f[k])+u*np.log(f[k+1]/f[k])))
        ph=float(phase[k]+u*(phase[k+1]-phase[k]));crossings.append({'Hz':fc,'phase_deg':ph,'PM_deg':180+ph,'direction':'descending' if db[k+1]<db[k] else 'ascending'})
    eig=np.linalg.eigvals(closed_A(c,power));maxreal=float(max(eig.real))
    result={'power_W':power,'stable_linear_poles':maxreal<0,'max_closed_loop_pole_real_per_s':maxreal,
      'closed_loop_poles':[{'real':float(z.real),'imag':float(z.imag)} for z in eig],
      'unity_crossings':crossings,'minimum_descending_PM_deg':min((x['PM_deg'] for x in crossings if x['direction']=='descending'),default=None),
      'open_loop_RHP_poles':1,'incremental_load_R_ohm':-c.vref**2/power}
    if with_gain_range:
        def stable(loggain):return max(np.linalg.eigvals(closed_A(c,power,10**loggain)).real)<0
        grid=np.linspace(-4,2,301);flags=[stable(float(x)) for x in grid]
        edges=[]
        for a,b,fa,fb in zip(grid,grid[1:],flags,flags[1:]):
            if fa!=fb:
                for _ in range(45):
                    m=(a+b)/2
                    if stable(m)==fa:a=m
                    else:b=m
                edges.append({'gain_multiplier':10**((a+b)/2),'gain_change_dB':20*(a+b)/2,'stable_above':not fa})
        result['closed_loop_gain_stability_edges']=edges
    return result

def command(t,direction,rate_mode='nominal'):
    p0,p1=(200.,1800.) if direction=='up' else (1800.,200.)
    start=200e-6;tr=1600/REQ['load_profile']['nominal_power_ramp_W_per_s']
    return p0+(p1-p0)*min(1.,max(0.,(t-start)/tr))

def output(c,I,vc,power,iload=None):
    if iload is not None:return vc+c.esr*(I-iload)
    z=vc+c.esr*I;disc=z*z-4*c.esr*power
    if disc<=0:raise RuntimeError('CPL high-voltage solution collapsed')
    return (z+math.sqrt(disc))/2

def make_rhs(c,profile):
    rate_limited=c.load_mode=='slew_limited_cpl';lead=bool(c.feedback_lead_zero_Hz)
    comp=bool(c.compensator_pole_Hz);comp_index=5 if lead else 4
    il_index=comp_index+int(comp)
    wi=2*math.pi*c.inner_Hz;Leq=c.L/c.phases;Req=c.phase_R/c.phases
    def fun(t,y):
        I,vc,z,q=y[:4];p=profile(t);vo=output(c,I,vc,p,y[il_index] if rate_limited else None)
        if vo<1:raise RuntimeError('Operating-band model collapsed; no hidden CPL voltage floor')
        il=y[il_index] if rate_limited else p/vo
        error=c.vref-vo
        elead=c.feedback_lead_pole_ratio*error+(1-c.feedback_lead_pole_ratio)*y[4] if lead else error
        raw=y[comp_index] if comp else z+c.Kp*elead;icmd=max(0.,min(c.current_limit,raw))
        lo=(-vo-Req*I)/Leq;hi=(.95*c.vin-vo-Req*I)/Leq
        di=max(lo,min(hi,wi*(q-I)))
        if I<=0 and di<0:di=0.
        dz=c.Ki*elead
        if (raw>c.current_limit and dz>0) or (raw<0 and dz<0):dz=0.
        ret=[di,(I-il)/c.C,dz,(icmd-q)/c.lag_s]
        if lead:ret.append(2*math.pi*c.feedback_lead_zero_Hz*c.feedback_lead_pole_ratio*(error-y[4]))
        if comp:ret.append(2*math.pi*c.compensator_pole_Hz*(z+c.Kp*elead-y[comp_index]))
        if rate_limited:ret.append(max(-3.5e6,min(3.5e6,(p/vo-il)/c.load_tracking_tau_s)))
        return ret
    return fun,il_index

def simulate(c,direction,dt=.25e-6,end=.001,save=False):
    p0=200. if direction=='up' else 1800.;i0=p0/c.vref
    rate_limited=c.load_mode=='slew_limited_cpl';lead=bool(c.feedback_lead_zero_Hz)
    comp=bool(c.compensator_pole_Hz);comp_index=5 if lead else 4
    il_index=comp_index+int(comp)
    y0=[i0,c.vref,i0,i0]+([0.] if lead else [])+([i0] if comp else [])+([i0] if rate_limited else [])
    wi=2*math.pi*c.inner_Hz;Leq=c.L/c.phases;Req=c.phase_R/c.phases
    fun,il_index=make_rhs(c,lambda t:command(t,direction))
    start=.0002;tr=1600/REQ['load_profile']['nominal_power_ramp_W_per_s'];rend=start+tr
    # Segment at command slope changes, avoiding integrator stepping across a corner.
    times=[];states=[];state=y0
    for a,b in [(0,start),(start,rend),(rend,end)]:
        tt=np.linspace(a,b,max(2,int(math.ceil((b-a)/dt))+1))
        sol=solve_ivp(fun,[a,b],state,t_eval=tt,rtol=2e-10 if rate_limited else 2e-7,atol=2e-11 if rate_limited else 2e-8,max_step=min(dt*2,c.load_tracking_tau_s/2) if rate_limited else dt*2)
        if not sol.success:raise RuntimeError(sol.message)
        times.extend(sol.t[:-1]);states.extend(sol.y.T[:-1]);state=sol.y[:,-1]
    times.append(end);states.append(state);t=np.asarray(times);Y=np.asarray(states)
    P=np.array([command(float(x),direction) for x in t]);V=np.array([output(c,*y[:2],p,y[il_index] if rate_limited else None) for y,p in zip(Y,P)])
    IL=Y[:,il_index] if rate_limited else P/V
    # Definition for slew-limited load: realized ramp ends when power reaches 99.9% of the commanded span.
    # Record this as a proposed finite-bandwidth test definition; no waiver of current slew.
    realized=P if not rate_limited else IL*V
    target=1800. if direction=='up' else 200.
    mask=(t>=start)&(abs(realized-target)<=1.6)
    realized_end=float(t[np.flatnonzero(mask)[0]]) if np.any(mask) else end
    ramp_end=rend if not rate_limited else max(rend,realized_end)
    bad=np.flatnonzero((t>=ramp_end)&(np.abs(V-6.25)+c.reserve_V>.125))
    settling=0. if not len(bad) else (float(t[bad[-1]+1]-ramp_end) if bad[-1]+1<len(t) else None)
    outside=np.max(np.abs(V-6.25))+c.reserve_V
    err=c.vref-V
    el=c.feedback_lead_pole_ratio*err+(1-c.feedback_lead_pole_ratio)*Y[:,4] if lead else err
    raw=Y[:,comp_index] if comp else Y[:,2]+c.Kp*el
    dIL=np.diff(IL)/np.diff(t)/1e6
    duty=[];saturated=[]
    for x,y,p in zip(t,Y,P):
        v=output(c,*y[:2],p,y[il_index] if rate_limited else None);di=fun(float(x),y)[0]
        duty.append((v+Req*y[0]+Leq*di)/c.vin)
        rawdi=wi*(y[3]-y[0]);lo=(-v-Req*y[0])/Leq;hi=(.95*c.vin-v-Req*y[0])/Leq
        saturated.append(rawdi<lo or rawdi>hi)
    m={'direction':direction,'load_mode':c.load_mode,'C_F':c.C,'ESR_ohm':c.esr,'Vin_V':c.vin,'vref_V':c.vref,
       'inner_Hz':c.inner_Hz,'lag_s':c.lag_s,'min_V':float(min(V)),'max_V':float(max(V)),
       'ripple_ESL_measurement_reserve_V':c.reserve_V,'total_peak_error_with_reserve_V':float(outside),
       'transient_band_model_pass':bool(outside<=.1875),'settling_after_model_ramp_s':settling,
       'settling_model_pass':settling is not None and settling<=.0001,
       'command_ramp_end_s':rend,'realized_99_9pct_ramp_end_s':realized_end,
       'max_abs_actual_load_slew_A_per_us':float(max(abs(dIL))),
       'current_command_saturated':bool(np.any(raw<0)|np.any(raw>c.current_limit)),
       'duty_saturated':bool(any(saturated)), 'max_total_inductor_current_A':float(max(Y[:,0])),
       'min_duty':float(min(duty)),'max_duty':float(max(duty))}
    if save:
        path=R/'results'/f'transient_{direction}_{c.load_mode}.csv'
        with path.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['t_s','Vout_V','total_inductor_A','load_A','commanded_power_W','actual_power_W','PI_integral_A','actuator_command_A'])
            w.writerows(zip(t[::4],V[::4],Y[::4,0],IL[::4],P[::4],(IL*V)[::4],Y[::4,2],Y[::4,3]))
    return m,(t,V,Y[:,0],IL,P)

if __name__=='__main__':
    c=Case()
    print('nominal',linear_metrics(c,1800,True))
    for direction in ['up','down']:
        m,_=simulate(c,direction,save=True);print(m)
    (R/'results/control_baseline.json').write_text(json.dumps(asdict(c),indent=2)+'\n')
