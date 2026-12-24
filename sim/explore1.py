"""Architecture exploration: output device, sizing, stage count, emitter peaking."""
from da import *
from concurrent.futures import ThreadPoolExecutor
cs=[]
for lec,nx in ((5,5),(5,4),(5,3),(2.5,8)):
  for lo in (250,320):
    for cde in (0,15e-15): cs.append(dict(dev="npn13G2v",nxc=nx,lec=lec,lo=lo,li=lo,VTT=5.2,Vcas=2.6,Cde=cde))
for nx in (4,6,8):
  for cde in (0,15e-15,30e-15): cs.append(dict(nxc=nx,VTT=4.5,Vcas=2.4,Vb=1.65,Cde=cde))
for N,I,RE,lo in ((6,16e-3,24,290),(10,9.6e-3,40,180)):
  cs.append(dict(nxc=int(I/2e-3),nx1=int(I/2e-3),N=N,I=I,RE=RE,lo=lo,li=lo,VTT=4.5,Vcas=2.4,Vb=1.65,Cde=15e-15*8/N))
if __name__=="__main__":
  for c,r in zip(cs,ThreadPoolExecutor(8).map(lambda c:summ(*sparam(**c)),cs)): print({k:v for k,v in c.items() if k not in('li','VTT','Vcas','Vb')},r)
