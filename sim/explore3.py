"""Re-tune with Magic-extracted wiring capacitance (layout fixed: only Cde, terminations, riser L, pitch)."""
from design import *
from concurrent.futures import ThreadPoolExecutor
import itertools
if __name__=="__main__":
    lines(5.,3.,85.,30.,57.)
    cs=[dict(pitch=pt,Cde=cd,Rbt=rb,Lstub=l) for pt,cd,rb,l in itertools.product((220.,250.),(14e-15,18e-15,22e-15),(45.,50.),(35e-12,))]+[dict(nxc=4,Cde=18e-15)]
    for c,r in zip(cs,ThreadPoolExecutor(8).map(lambda c:sparam(80e9,40,**c)[:4],cs)): print(c,summ(*r),np.round(20*np.log10(abs(r[2]))[[0,4,9,14,19,24,29,34,39]],1))
