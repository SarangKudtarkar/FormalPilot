`ifndef VERILATOR
module testbench;
  reg [4095:0] vcdfile;
  reg clock;
`else
module testbench(input clock, output reg genclock);
  initial genclock = 1;
`endif
  reg genclock = 1;
  reg [31:0] cycle = 0;
  reg [0:0] PI_sel;
  reg [3:0] PI_b;
  reg [3:0] PI_a;
  formal_top UUT (
    .sel(PI_sel),
    .b(PI_b),
    .a(PI_a)
  );
`ifndef VERILATOR
  initial begin
    if ($value$plusargs("vcd=%s", vcdfile)) begin
      $dumpfile(vcdfile);
      $dumpvars(0, testbench);
    end
    #5 clock = 0;
    while (genclock) begin
      #5 clock = 0;
      #5 clock = 1;
    end
  end
`endif
  initial begin
`ifndef VERILATOR
    #1;
`endif

    // state 0
    PI_sel = 1'b0;
    PI_b = 4'b0000;
    PI_a = 4'b0000;
  end
  always @(posedge clock) begin
    // state 1
    if (cycle == 0) begin
      PI_sel <= 1'b1;
      PI_b <= 4'b0000;
      PI_a <= 4'b0010;
    end

    genclock <= cycle < 1;
    cycle <= cycle + 1;
  end
endmodule
