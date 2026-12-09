module formal_top (
    input wire [3:0] a,
    input wire [3:0] b,
    input wire       sel
);

    wire [3:0] reference_y;
    wire [3:0] implementation_y;

    assign reference_y      = sel ? a : b;

    // Intentional bug: mux inputs are reversed.
    assign implementation_y = sel ? b : a;

    always @* begin
        assert(reference_y == implementation_y);
    end

endmodule
