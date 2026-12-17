# 课堂演示任务：ready-valid 重叠序列检测器

实现唯一模块 `seq1011`。提交物必须是 SystemVerilog RTL，端口必须完全一致：

```systemverilog
module seq1011 (
    input  logic clk,
    input  logic rst_n,
    input  logic in_valid,
    output logic in_ready,
    input  logic in_bit,
    output logic out_valid,
    input  logic out_ready,
    output logic match
);
```

功能与协议：

输出要求：只输出一个名为 `seq1011` 的模块，不要输出 testbench、解释文字或 Markdown 围栏。
