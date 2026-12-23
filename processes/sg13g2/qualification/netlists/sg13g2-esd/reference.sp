* Direct SG13G2 5e6d592e device cards for the six ESD cells, no ESD subcircuit
* Pins follow the native order VDD PAD VSS, or VDD VSS for the clamps.
* Load psp103.osdi and run in the folder that holds the package's models.
* Other rows: mos_ff with 85, mos_ss with 27.
.lib cornerMOSlv.lib mos_tt
* The PSP cards read these names from the wrapper that includes them.
.param w=168u l=0.36u ng=1 rfmode=0 pre_layout=1
.include sg13g2_moslv_parm.lib
.include sg13g2_esd.lib
.temp 27
* 0.8 V across the pad diode, one copy (a) and two (c)
* 0.6 V across the well junction with the pad diode off (b)
D1a p1a k1a diodevdd_mod area=35 pj=58.08
D1as s1a k1a dsub_2kv_mod area=224.9559 pj=81.12
D1b p1b k1b diodevdd_mod area=35 pj=58.08
D1bs s1b k1b dsub_2kv_mod area=224.9559 pj=81.12
D1c p1c k1c diodevdd_mod area=35 pj=58.08 m=2
D1cs s1c k1c dsub_2kv_mod area=224.9559 pj=81.12 m=2
D2a p2a k2a diodevdd_mod area=70 pj=116.2
D2as s2a k2a dsub_4kv_mod area=381.0339 pj=90.32
D2b p2b k2b diodevdd_mod area=70 pj=116.2
D2bs s2b k2b dsub_4kv_mod area=381.0339 pj=90.32
D2c p2c k2c diodevdd_mod area=70 pj=116.2 m=2
D2cs s2c k2c dsub_4kv_mod area=381.0339 pj=90.32 m=2
D3a s3a p3a diodevss_mod area=35 pj=58.08
D3as s3a k3a dsub_2kv_mod area=224.9559 pj=81.12
D3b s3b p3b diodevss_mod area=35 pj=58.08
D3bs s3b k3b dsub_2kv_mod area=224.9559 pj=81.12
D3c s3c p3c diodevss_mod area=35 pj=58.08 m=2
D3cs s3c k3c dsub_2kv_mod area=224.9559 pj=81.12 m=2
D4a s4a p4a diodevss_mod area=70 pj=116.2
D4as s4a k4a dsub_4kv_mod area=381.0339 pj=90.32
D4b s4b p4b diodevss_mod area=70 pj=116.2
D4bs s4b k4b dsub_4kv_mod area=381.0339 pj=90.32
D4c s4c p4c diodevss_mod area=70 pj=116.2 m=2
D4cs s4c k4c dsub_4kv_mod area=381.0339 pj=90.32 m=2
* Clamps at 1.2 V (a), 3.3 V (b), -0.7 V (c) and two copies at 3.3 V (d)
N5a k5a s5a s5a s5a nmoscl_psp w=168u l=0.36u nf=1 as=58e-12 ad=58e-12 pd=336u ps=336u mult=1 dta=0 ngcon=2
N5b k5b s5b s5b s5b nmoscl_psp w=168u l=0.36u nf=1 as=58e-12 ad=58e-12 pd=336u ps=336u mult=1 dta=0 ngcon=2
N5c k5c s5c s5c s5c nmoscl_psp w=168u l=0.36u nf=1 as=58e-12 ad=58e-12 pd=336u ps=336u mult=1 dta=0 ngcon=2
N5d k5d s5d s5d s5d nmoscl_psp w=168u l=0.36u nf=1 as=58e-12 ad=58e-12 pd=336u ps=336u mult=2 dta=0 ngcon=2
N6a k6a s6a s6a s6a nmoscl_psp w=168u l=0.36u nf=1 as=114e-12 ad=114e-12 pd=672u ps=672u mult=1 dta=0 ngcon=2
N6b k6b s6b s6b s6b nmoscl_psp w=168u l=0.36u nf=1 as=114e-12 ad=114e-12 pd=672u ps=672u mult=1 dta=0 ngcon=2
N6c k6c s6c s6c s6c nmoscl_psp w=168u l=0.36u nf=1 as=114e-12 ad=114e-12 pd=672u ps=672u mult=1 dta=0 ngcon=2
N6d k6d s6d s6d s6d nmoscl_psp w=168u l=0.36u nf=1 as=114e-12 ad=114e-12 pd=672u ps=672u mult=2 dta=0 ngcon=2
V1ak k1a 0 1.2
V1ap p1a 0 2.0
V1as s1a 0 0
V1bk k1b 0 -0.6
V1bp p1b 0 -0.6
V1bs s1b 0 0
V1ck k1c 0 1.2
V1cp p1c 0 2.0
V1cs s1c 0 0
V2ak k2a 0 1.2
V2ap p2a 0 2.0
V2as s2a 0 0
V2bk k2b 0 -0.6
V2bp p2b 0 -0.6
V2bs s2b 0 0
V2ck k2c 0 1.2
V2cp p2c 0 2.0
V2cs s2c 0 0
V3ak k3a 0 1.2
V3ap p3a 0 -0.8
V3as s3a 0 0
V3bk k3b 0 -0.6
V3bp p3b 0 0
V3bs s3b 0 0
V3ck k3c 0 1.2
V3cp p3c 0 -0.8
V3cs s3c 0 0
V4ak k4a 0 1.2
V4ap p4a 0 -0.8
V4as s4a 0 0
V4bk k4b 0 -0.6
V4bp p4b 0 0
V4bs s4b 0 0
V4ck k4c 0 1.2
V4cp p4c 0 -0.8
V4cs s4c 0 0
V5ak k5a 0 1.2
V5as s5a 0 0
V5bk k5b 0 3.3
V5bs s5b 0 0
V5ck k5c 0 -0.7
V5cs s5c 0 0
V5dk k5d 0 3.3
V5ds s5d 0 0
V6ak k6a 0 1.2
V6as s6a 0 0
V6bk k6b 0 3.3
V6bs s6b 0 0
V6ck k6c 0 -0.7
V6cs s6c 0 0
V6dk k6d 0 3.3
V6ds s6d 0 0
.control
set numdgt=16
op
print i(v1ak)
print i(v1ap)
print i(v1as)
print i(v1bk)
print i(v1bp)
print i(v1bs)
print i(v1ck)
print i(v1cp)
print i(v1cs)
print i(v2ak)
print i(v2ap)
print i(v2as)
print i(v2bk)
print i(v2bp)
print i(v2bs)
print i(v2ck)
print i(v2cp)
print i(v2cs)
print i(v3ak)
print i(v3ap)
print i(v3as)
print i(v3bk)
print i(v3bp)
print i(v3bs)
print i(v3ck)
print i(v3cp)
print i(v3cs)
print i(v4ak)
print i(v4ap)
print i(v4as)
print i(v4bk)
print i(v4bp)
print i(v4bs)
print i(v4ck)
print i(v4cp)
print i(v4cs)
print i(v5ak)
print i(v5as)
print i(v5bk)
print i(v5bs)
print i(v5ck)
print i(v5cs)
print i(v5dk)
print i(v5ds)
print i(v6ak)
print i(v6as)
print i(v6bk)
print i(v6bs)
print i(v6ck)
print i(v6cs)
print i(v6dk)
print i(v6ds)
.endc
.end
