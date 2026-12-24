"""Post-layout fine tune: which Cde / Rbt / wiring sensitivity"""
from design import *
from concurrent.futures import ThreadPoolExecutor
cs=[dict(),dict(Cde=12e-15),dict(Cde=16e-15),dict(Cde=26e-15),dict(Rbt=40.),dict(Rbt=50.),dict(Cwo=22e-15,Cwm=12e-15),dict(pitch=240.)]
if __name__=="__main__":
    for c,r in zip(cs,ThreadPoolExecutor(6).map(lambda c:sparam(100e9,50,**c)[:4],cs)): print(c,summ(*r),np.round(20*np.log10(abs(r[2]))[[0,2,4,9,14,19,24,29,34,39,44]],1))
