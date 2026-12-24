"""Summarise KLayout .lyrdb DRC reports: rule, count, example location."""
import sys, glob, collections, xml.etree.ElementTree as ET
n = collections.Counter(); ex = {}; de = {}
for f in glob.glob(sys.argv[1]+"/*.lyrdb"):
    r = ET.parse(f).getroot()
    for c in r.iter("category"):
        if c.find("name") is not None: de[c.find("name").text.strip("'")] = (c.findtext("description") or "")[:110]
    for i in r.iter("item"):
        c = i.findtext("category").strip("'"); n[c] += 1; ex.setdefault(c, []).append((i.findtext("cell"), i.find("values/value").text[:90]))
for c, k in n.most_common(): print(k, c, "|", de.get(c, ""), "|", ex[c][:int(sys.argv[2]) if len(sys.argv) > 2 else 2])
print("TOTAL", sum(n.values()))
