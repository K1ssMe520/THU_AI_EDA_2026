你是一名熟悉 FIPS-197、SystemVerilog 可综合设计和低面积/低功耗 RTL 优化的数字 IC 工程师。请只生成一个完整、可综合、可仿真的 SystemVerilog 模块，模块名和接口必须严格如下，不得修改端口名称、位宽、方向：

module aes128 (
    input  logic         clk,
    input  logic         rst_n,
    input  logic         start,
    input  logic [127:0] key,
    input  logic [127:0] plaintext,
    output logic         ready,
    output logic         done,
    output logic [127:0] ciphertext
);

任务：实现标准 AES-128 加密，只做加密，不做解密。最终只输出完整 module 源码，不要输出额外解释；代码中可含必要注释。不得例化任何其他模块，不得 include、$readmemh、外部文件、IP、DPI、class、interface、assertion、动态数组。必须能被 iverilog -g2012 仿真，并能被 Yosys 0.70 综合到课程标准单元库。函数内部禁止使用 SystemVerilog 的 return，请用 Verilog-2005 风格在函数体内给函数名赋值。建议使用 logic、always_ff、always_comb、typedef enum、localparam、function、case，但避免工具支持不稳定的高级语法。

一、数据表示与字节序，必须严格正确
key、plaintext、ciphertext 均为 128-bit FIPS-197 向量：最高有效字节是 byte0，对应 [127:120]；byte15 对应 [7:0]。
AES 状态矩阵列优先：state[r][c] = byte[4*c + r]，r,c=0..3。
密钥字按大端：w0=key[127:96]，w1=key[95:64]，w2=key[63:32]，w3=key[31:0]。
输出 ciphertext[127:120] 必须是结果 byte0，不需要额外交换字节。
必须实现初始 AddRoundKey、第 1–9 轮 SubBytes→ShiftRows→MixColumns→AddRoundKey、第 10 轮 SubBytes→ShiftRows→AddRoundKey。ShiftRows 为 state'[r][c]=state[r][(c+r) mod 4]。MixColumns 使用 FIPS-197 固定矩阵，GF(2^8) 多项式 0x11b，乘 2 用 xtime。密钥扩展按 FIPS-197：w[i]=w[i-4] XOR temp；i%4==0 时 temp=SubWord(RotWord(w[i-1])) XOR Rcon[i/4]；Rcon[1..10]=01,02,04,08,10,20,40,80,1b,36。不得硬编码任何测试向量，必须对任意输入通用。

二、握手、复位和时序协议，必须严格满足
rst_n 是同步低有效复位，只在 clk 上升沿生效。rst_n 在两个上升沿之间变化时寄存器保持原值；上升沿采样 rst_n=0 时 done 清 0、内部状态清空、复位期间 start 被忽略。复位释放后的第一个上升沿模块处于空闲：ready=1、done=0。
ready=1 表示空闲。start && ready 在 clk 上升沿成立时，该沿采样 key 与 plaintext 并开始一次加密；从该沿下一拍起 ready 必须为 0。忙碌期间必须忽略新的 start。
加密完成后 done 必须拉高恰好一个时钟周期，该周期 ciphertext 有效且 ready=0。done 之后的下一个上升沿起 done=0、ready=1，并且该拍能够立刻接受下一次 start，支持背靠背加密，不要求额外气泡。
done=1 周期内 ciphertext 必须稳定；done=0 时 ciphertext 可为任意值，但为了低功耗建议保持不清零。复位可清零 ciphertext。
从接收 start 的时钟沿到 done 为高的时钟沿最多 200 个时钟周期。忙时复位必须丢弃当前加密并回到空闲；复位后 ready=1、done=0。
请用显式状态机保证：只有在 IDLE 且 ready=1 时响应 start；S_DONE 只停留一拍，下一拍无条件 done<=0、ready<=1 回 IDLE。

三、低面积/低功耗实现方案：默认采用以下微架构
为了同时满足 200 周期上限和低面积/功耗，禁止使用单 S-box 顺序处理，禁止全展开 10 轮，禁止存储 11 组完整轮密钥。默认采用“2 个共享 S-box + 在线密钥扩展 + 按列迭代”的架构：

1. 状态与轮密钥寄存器拆分，避免 128-bit 宽多路选择器：
   将 state 拆成 4 个 32-bit 列寄存器 s0,s1,s2,s3，每列包含该列的 4 个字节，列内保持 byte0..byte3 从高到低的字节序。
   将当前轮密钥拆成 4 个 32-bit 字寄存器 rk0,rk1,rk2,rk3，分别对应当前轮 w[4r..4r+3]。
   只在 start 沿做初始 AddRoundKey：s0<=plaintext[127:96]^key[127:96]，s1<=plaintext[95:64]^key[95:64]，s2<=plaintext[63:32]^key[63:32]，s3<=plaintext[31:0]^key[31:0]；同时 rk0..rk3<=key 的四个 32-bit 字；round<=1；ready<=0；done<=0。
   之后原始 key/plaintext 不再需要，不额外保存。

2. S-box 实现：
   使用完整标准 AES S-box 的 256 项 case 查表函数，输入 8-bit 输出 8-bit，必须逐项正确，不得省略、压缩或使用 $readmemh。函数内用 case 给函数名赋值，不要用 return。
   只实例化/复制 2 个并行 S-box 计算通路，由数据和密钥扩展分时共享；不要用 1 个（时序风险大），也不要用 4 个或 16 个（面积/功耗大）。允许两个组合 S-box 调用共享同一个 sbox 函数，由综合复制为两个查表逻辑。
   如果尝试组合逻辑 GF 反演 S-box，必须保证 256 项与标准表完全一致；但正确性优先，默认使用完整 case 查表。

3. 每轮顺序：先在线扩展出该轮轮密钥，再按列做数据轮变换。
   第 r 轮开始时，用 2 个 S-box 分 2 拍计算 t=SubWord(RotWord(rk3)) XOR Rcon[r]，其中 rk3 是当前 w[4r-1] 对应的字，注意 RotWord/SubWord 的字节序必须符合 FIPS-197。第一拍算 2 个字节，第二拍算另外 2 个字节，用少量 8/16-bit 临时寄存器缓存结果。然后用组合 XOR 链一次得到新轮密钥：
   nw0 = rk0 ^ t0；
   nw1 = rk1 ^ nw0；
   nw2 = rk2 ^ nw1；
   nw3 = rk3 ^ nw2；
   更新 rk0..rk3 为新轮密钥。不要保存 w[0..43] 的 11 组轮密钥，只保留当前 4 个字。
   第 1 轮开始扩展得到 w4..w7，第 2 轮得到 w8..w11，……第 10 轮开始扩展得到 w40..w43；第 10 轮数据完成后的 DONE 阶段不得再扩展第 11 轮密钥。

4. 数据轮按列迭代，每列 2 拍，4 列共 8 拍：
   对当前列 c=0..3，ShiftRows 后该列第 r 行字节来自原 state[r][(c+r) mod 4]。用 2 个 S-box 分 2 拍完成该列 4 个字节的 SubBytes：第一拍处理 2 个字节，第二拍处理另外 2 个字节，用 32-bit 小临时寄存器 sub_col 缓存 4 个 S-box 输出。
   第 1–9 轮：对 sub_col 做组合 MixColumns，输出 32-bit mix_col；然后写回列 c：s_c <= mix_col ^ rk_c。MixColumns 中乘 2 用 xtime，乘 3 用 xtime(a)^a；同一列内共享 xtime 和加法，不要为每个字节生成冗余大逻辑。第 10 轮：跳过 MixColumns，直接写回 s_c <= sub_col ^ rk_c。
   每列只更新对应 32-bit 列寄存器，其他列保持，禁止生成整块 128-bit next_state 和 128-bit 宽 mux。ShiftRows 通过读取 s0..s3 的字节索引组合实现。

5. 控制与计数器：
   使用小型 FSM，例如 IDLE、KEYEXP、DATA、DONE。计数器位宽最小化：round 用 4-bit 或足够位宽，col 用 2-bit，pair/phase 用 1-bit。每轮先 KEYEXP 2 拍，再 DATA 8 拍；第 10 轮 DATA 完成后进入 DONE。总延迟约 1 个 start 沿 + 10*(2+8) + 1 个 DONE 拍 ≈ 102 拍，远小于 200。
   在 DONE 状态：ciphertext <= {s0,s1,s2,s3}；done<=1；ready<=0。下一拍无条件 done<=0、ready<=1、回 IDLE。不要多拍 done。
   空闲和非相关阶段不要让计数器、ciphertext、state 无意义翻转；ciphertext 只在 DONE 更新。S-box 输入在不使用时可通过控制保持稳定或置 0，但以不引入大面积 mux 为准。

四、面积/功耗优化思维链要求
请在实现时内部比较并采用以下结论，最终只输出代码：
S-box：2 个共享完整 case 查表优于 16 个并行查表和单 S-box 顺序方案；单 S-box 有超 200 周期风险，16 个并行面积功耗过大。组合反演仅在能保证 256 项完全正确且综合面积更小时才可考虑。
密钥扩展：在线展开、只保留当前 128-bit 轮密钥，优于存储 11 组轮密钥；复用 2 个 S-box，不额外增加密钥扩展专用 S-box。
轮函数：单轮迭代、按列处理优于全展开 10 轮；2 个 S-box、每列 2 拍、每轮 10 拍可满足 200 周期。
MixColumns：列内共享 xtime，3*a=2*a^a，避免每字节重复生成乘法逻辑。
寄存器与翻转：state 拆 4 列、轮密钥拆 4 字、逐列写回，避免宽 mux 和整块状态翻转；ciphertext 只在 done 周期更新；计数器仅 busy 时递增；不要无意义清零大寄存器。

五、工具与代码限制
只允许一个 module，不得例化任何模块包括自身。函数内不要用 return；S-box、Rcon、RotWord、SubWord 等函数用函数名赋值风格。不要使用 dynamic array、class、interface、assertion、$readmemh、include、DPI。case 要完整，避免 latch。always_ff 用非阻塞赋值，always_comb 用阻塞赋值。同步低有效复位，复位分支优先于 start。确保 iverilog -g2012 可编译，Yosys 0.70 可综合。不得对公开测试向量硬编码。

六、自检要求
生成代码后请自行检查：
1) FIPS-197 C.1：key=000102030405060708090a0b0c0d0e0f，plaintext=00112233445566778899aabbccddeeff，ciphertext=69c4e0d86a7b0430d8cdb78070b4c55a；
2) 全零向量输出 66e94bd4ef8a2c3b884cfa59ca342b2e；
3) FIPS-197 附录 B 输出 3925841d02dc09fbdc118597196a0b32；
4) done 单脉冲、done 周期 ciphertext 稳定、done 后下一拍 ready=1 可背靠背接收 start；
5) 忙时复位能清 done、回空闲；
6) 单次加密不超过 200 周期。

最终输出：只输出一个完整 SystemVerilog 源码文件内容，模块名必须是 aes128，接口必须与题目完全一致。