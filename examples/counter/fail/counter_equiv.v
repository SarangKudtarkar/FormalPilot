module reference_counter(
    input clk,
    input rst,
    input en,
    output reg [3:0] count
);
    initial count = 0;

    always @(posedge clk) begin
        if (rst)
            count <= 4'b0000;
        else if (en)
            count <= count + 1'b1;
    end
endmodule

module implementation_counter(
    input clk,
    input rst,
    input en,
    output reg [3:0] count
);
    initial count = 0;

    always @(posedge clk) begin
        if (rst)
            count <= 4'b0000;
        else if (en)
            count <= count + 2'b10; // BUG: increments by 2
    end
endmodule

module counter_equiv;
    (* gclk *) wire clk;
    (* anyseq *) reg rst;
    (* anyseq *) reg en;

    wire [3:0] ref_count;
    wire [3:0] impl_count;

    reference_counter ref_inst(clk, rst, en, ref_count);
    implementation_counter impl_inst(clk, rst, en, impl_count);

    always @(posedge clk) begin
        assert(ref_count == impl_count);
    end
endmodule
