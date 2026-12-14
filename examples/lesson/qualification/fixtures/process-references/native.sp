Loaded inverters and capacitor - direct primitives, no process library
.temp 27
.model down nmos (level=1 kp=0.004 vto=0.5)
.model up pmos (level=1 kp=0.004 vto=-0.5)
Vrail supply 0 1.5
MN1 low supply 0 0 down l=1u w=1u
MP1 low supply supply supply up l=1u w=1u
Rpullup supply low 1000
MN2 high 0 0 0 down l=1u w=1u
MP2 high 0 supply supply up l=1u w=1u
Rpulldown high 0 1000
Vcap c 0 dc 0 ac 1
Cref c 0 1e-12
.control
set numdgt=14
op
print v(low) v(high)
ac lin 1 1meg 1meg
print imag(i(vcap))
quit
.endc
.end
