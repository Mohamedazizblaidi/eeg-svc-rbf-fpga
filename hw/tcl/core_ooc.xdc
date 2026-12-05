# core_ooc.xdc -- Stage 4, out-of-context core-only timing/resource run.
# Research flag, never a diagnosis, not a medical device.
# No pin constraints: produces clean core LUT/FF/BRAM/DSP and WNS numbers.
create_clock -name clk -period 10.000 -waveform {0 5} [get_ports clk]
