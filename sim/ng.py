"""Minimal ngspice runner: run a netlist, return requested vectors as numpy arrays."""
import os, subprocess, tempfile, pathlib, shutil
import numpy as np
PDK = os.environ.get("PDK_ROOT_IHP", os.path.expanduser("~/eda/IHP-Open-PDK")) + "/ihp-sg13g2"
MODELS = PDK + "/libs.tech/ngspice/models"
NGSPICE = os.environ.get("NGSPICE", "ngspice")

def run(net, analysis, vecs, pre="", post="", timeout=300, keep=None):
    """net: circuit cards. analysis: control line(s). vecs: ngspice expressions (real).
    Returns array [npts, 1+len(vecs)], first column = sweep."""
    d = tempfile.mkdtemp(prefix="ng_")
    try:
        deck = f"""* auto
{net}
.control
set wr_singlescale
set numdgt=9
option numdgt=9
set num_threads=1
{pre}
{analysis}
{post}
wrdata out.txt {' '.join(vecs)}
quit
.endc
.end
"""
        pathlib.Path(d, "a.cir").write_text(deck)
        if keep: pathlib.Path(keep).write_text(deck)
        ini = pathlib.Path(d, ".spiceinit")
        ini.write_text("set ngbehavior=hsa\nset ng_nomodcheck\noption klu\n" + os.environ.get("NG_INIT", ""))
        p = subprocess.run([NGSPICE, "-b", "a.cir"], cwd=d, capture_output=True, text=True, timeout=timeout)
        f = pathlib.Path(d, "out.txt")
        if not f.exists():
            raise RuntimeError(p.stdout[-3000:] + p.stderr[-3000:])
        return np.loadtxt(f)
    finally:
        shutil.rmtree(d, ignore_errors=True)

def lib(corner="typ"):
    return f'.lib {MODELS}/cornerHBT.lib hbt_{corner}'
