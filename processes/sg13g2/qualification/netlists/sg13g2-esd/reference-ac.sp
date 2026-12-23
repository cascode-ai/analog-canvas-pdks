* Direct cards, pin currents for 1 V at 1 MHz on the pad, or on VDD of the clamps
.lib cornerMOSlv.lib mos_tt
* The PSP cards read these names from the wrapper that includes them.
.param w=168u l=0.36u ng=1 rfmode=0 pre_layout=1
.include sg13g2_moslv_parm.lib
.include sg13g2_esd.lib
.temp 27
D1 p1 k1 diodevdd_mod area=35 pj=58.08
D1s s1 k1 dsub_2kv_mod area=224.9559 pj=81.12
D2 p2 k2 diodevdd_mod area=70 pj=116.2
D2s s2 k2 dsub_4kv_mod area=381.0339 pj=90.32
D3 s3 p3 diodevss_mod area=35 pj=58.08
D3s s3 k3 dsub_2kv_mod area=224.9559 pj=81.12
D4 s4 p4 diodevss_mod area=70 pj=116.2
D4s s4 k4 dsub_4kv_mod area=381.0339 pj=90.32
N5 k5 s5 s5 s5 nmoscl_psp w=168u l=0.36u nf=1 as=58e-12 ad=58e-12 pd=336u ps=336u mult=1 dta=0 ngcon=2
N6 k6 s6 s6 s6 nmoscl_psp w=168u l=0.36u nf=1 as=114e-12 ad=114e-12 pd=672u ps=672u mult=1 dta=0 ngcon=2
V1k k1 0 1.2
V1p p1 0 0.6 AC 1
V1s s1 0 0
V2k k2 0 1.2
V2p p2 0 0.6 AC 1
V2s s2 0 0
V3k k3 0 1.2
V3p p3 0 0.6 AC 1
V3s s3 0 0
V4k k4 0 1.2
V4p p4 0 0.6 AC 1
V4s s4 0 0
V5k k5 0 1.2 AC 1
V5s s5 0 0
V6k k6 0 1.2 AC 1
V6s s6 0 0
.control
set numdgt=16
ac lin 1 1Meg 1Meg
print i(v1k)
print i(v1p)
print i(v1s)
print i(v2k)
print i(v2p)
print i(v2s)
print i(v3k)
print i(v3p)
print i(v3s)
print i(v4k)
print i(v4p)
print i(v4s)
print i(v5k)
print i(v5s)
print i(v6k)
print i(v6s)
.endc
.end
