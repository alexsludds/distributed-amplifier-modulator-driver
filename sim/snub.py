"""Robustness of the tail-node common-mode snubber against wiring inductance and process."""
from cmfix import *
cs = [dict(Lcb=l*1e-12, Rcb=q, Rsn=a, Csn=b*1e-15, Lsn=z*1e-12) for a, b in ((13, 400), (20, 400)) for l, q, z in ((3, 1, 8), (5, 1, 8), (5, 1, 16), (5, 2, 8), (8, 1, 8), (8, 2, 8), (10, 1, 8))]
for c, r in zip(cs, ThreadPoolExecutor(8).map(one, cs)): print(f"Rsn {c['Rsn']} Csn {c['Csn']*1e15:.0f}f Lsn {c['Lsn']*1e12:2.0f}p Lcb {c['Lcb']*1e12:2.0f}p Rcb {c['Rcb']} :", r)
