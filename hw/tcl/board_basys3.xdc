# board_basys3.xdc -- Stage 4, Basys 3 board-constrained implementation.
# Research flag, never a diagnosis, not a medical device.
#
# WARNING: pin assignments below follow commonly published Basys 3 pin numbers
# and MUST be verified against the official Digilent Basys 3 master XDC before
# any bitstream is downloaded to hardware. They were NOT verified in Stage 4
# because no Vivado tool was available in the authoring environment.
# Top module expected: top_uart (clk, rst, uart_rx, uart_tx, led_decision, led_busy).

create_clock -name clk -period 10.000 -waveform {0 5} [get_ports clk]
set_property -dict { PACKAGE_PIN W5  IOSTANDARD LVCMOS33 } [get_ports clk]

set_property -dict { PACKAGE_PIN U18 IOSTANDARD LVCMOS33 } [get_ports rst]
set_property -dict { PACKAGE_PIN A18 IOSTANDARD LVCMOS33 } [get_ports uart_rx]
set_property -dict { PACKAGE_PIN B18 IOSTANDARD LVCMOS33 } [get_ports uart_tx]

set_property -dict { PACKAGE_PIN U16 IOSTANDARD LVCMOS33 } [get_ports led_decision]
set_property -dict { PACKAGE_PIN E19 IOSTANDARD LVCMOS33 } [get_ports led_busy]
