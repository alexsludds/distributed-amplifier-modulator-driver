"""Compare extracted vs reference netlist device by device, by net degree."""
import klayout.db as db, sys, os, collections
H=os.path.dirname(os.path.abspath(__file__))+"/out/lvs/"
l=db.LayoutVsSchematic(); l.read(H+"da_mzm_driver.lvsdb")
def cnt(nl):
    c=[q for q in nl.each_circuit_top_down()][0]; n=collections.Counter()
    for d in c.each_device(): n[(d.device_class().name.upper(),)+tuple((p.name,round(d.parameter(p.name),3)) for p in d.device_class().parameter_definitions() if p.is_primary)]+=1
    return c,n
a,na=cnt(l.netlist()); b,nb=cnt(l.reference)
for k in sorted(set(na)|set(nb),key=str): print("OK " if na[k]==nb[k] else "XX ",na[k],nb[k],k)
print("pins", [p.name() for p in a.each_pin()], [p.name() for p in b.each_pin()])
print("nets",len(list(a.each_net())),len(list(b.each_net())))
for n in a.each_net():
    if n.expanded_name() and not n.expanded_name().startswith("$"): print(n.expanded_name(), n.terminal_count())
x=l.xref(); 
for cp in x.each_circuit_pair():
    for k,it in (("net",x.each_net_pair(cp)),("dev",x.each_device_pair(cp)),("pin",x.each_pin_pair(cp))):
        s=collections.Counter(str(p.status()) for p in it); print(k,s)
    for p in list(x.each_net_pair(cp)):
        if "Match" != str(p.status()).split(".")[-1].split(" ")[0]:
            f=p.first();s=p.second(); print(p.status(), f and (f.expanded_name(),f.terminal_count()), s and (s.expanded_name(),s.terminal_count()))
