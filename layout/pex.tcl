drc off
crashbackups stop
gds read pexcell.gds
load pexcell
select top cell
port makeall
extract style ngspice()
extract do local
extract no all
extract do capacitance
extract do coupling
extract all
ext2spice lvs
ext2spice cthresh 0.05
ext2spice rthresh infinite
ext2spice -o pexcell.spice
quit -noprompt
