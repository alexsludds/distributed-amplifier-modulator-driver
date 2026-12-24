"""Low-frequency response with external DC-blocking capacitors in series with each input (50 ohm source) -> results/lowf.json
fhp: frequency where the gain is 3 dB below its 1 GHz value"""
from design import *
from concurrent.futures import ThreadPoolExecutor
CB = 100e-9
def lowf(cb=CB, **k):
    net, p = core(**k); src = "\n".join(f"Vs{q} s{q} 0 dc 0 ac {v}\nRs{q} s{q} b{q} 50\nCb{q} b{q} i{q}pad {cb}" for q, v in (("p", .5), ("n", -.5)))
    d = run(net+"\n"+src+"\n"+RL(p), "ac dec 40 100 10e9", ["vr(oppad)-vr(onpad)", "vi(oppad)-vi(onpad)"]); f = d[:, 0]; g = 20*np.log10(2*abs(d[:, 1]+1j*d[:, 2])); r = g-np.interp(1e9, f, g)
    b = np.where(r < -3)[0]; b = b[f[b] < 1e8]; i = b[-1]; fhp = 10**np.interp(-3, r[i:i+2], np.log10(f[i:i+2])); m = (f > 1e6) & (f < 1e9)
    return dict(fhp_kHz=fhp/1e3, g1G=np.interp(1e9, f, g), dmin=r[m].min(), dmax=r[m].max(), step_1M=float(np.interp(1e6, f, r)))
if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex: o = dict(zip(CORN, ex.map(lambda k: lowf(**k), CORN.values()))); s = dict(zip((10, 16, 18, 22, 47), ex.map(lambda c: lowf(c*1e-9), (10, 16, 18, 22, 47))))
    json.dump(dict(cb_nF=CB*1e9, corners=o, sweep=s), open(os.path.dirname(os.path.abspath(__file__))+"/../results/lowf.json", "w"), indent=1, default=float)
    for k, v in {**o, **s}.items(): print(k, {a: round(float(b), 2) for a, b in v.items()})
