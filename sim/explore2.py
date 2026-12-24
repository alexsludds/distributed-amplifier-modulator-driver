"""Line width / pitch / peaking sweep with pessimistic wiring parasitics."""
from design import *
from concurrent.futures import ThreadPoolExecutor
import itertools
if __name__=="__main__":
    X=dict(Cwo=9e-15,Cwm=6e-15,Cwb=6e-15)
    cs=[dict(pitch=pt,wi=wi,wo=wo,Cde=cd,**X) for pt,wi,wo,cd in itertools.product((170.,200.,230.),(4.,7.,10.),(4.,6.),(20e-15,30e-15))]
    list(map(lambda k:lines(*k),itertools.product((4.,6.),(4.,7.,10.),(80.,),(40.,))))
    for c,r in zip(cs,ThreadPoolExecutor(8).map(lambda c:summ(*sparam(**c)[:4]),cs)): print(c['pitch'],c['wi'],c['wo'],c['Cde'],r)
