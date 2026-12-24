"""Junction temperature of the hottest HBTs in every corner, quiescent (thermal node of the VBIC model + chip temperature) -> results/tj.json"""
from design import *
from concurrent.futures import ThreadPoolExecutor
def tj(k):
    net, p = core(**k); n = [f"x{q}{a}{i}" for i in range(1, 9) for q in ("q", "c") for a in "pn"]+[f"xt{i}" for i in range(1, 9)]
    d = run(net+f"\nVsp sp 0 {p['VBB']}\nRsp sp ippad 50\nRsn sp inpad 50\n"+RL(p), f"dc Vtt {p['VTT']} {p['VTT']+.001} 0.001", [f"v({x}.t)" for x in n])[0, 1:]
    g = lambda c: float(p['T']+max(v for v, x in zip(d, n) if x[1] == c)); return dict(chip=p['T'], input=g("q"), cascode=g("c"), tail=g("t"))
if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex: o = dict(zip(CORN, ex.map(tj, CORN.values())))
    json.dump(o, open(os.path.dirname(os.path.abspath(__file__))+"/../results/tj.json", "w"), indent=1); [print(k, {a: round(b) for a, b in v.items()}) for k, v in o.items()]
