# a-material — 材质块 / 贴图格式静态逆向小结

范围：SS3DGeometryForMuk.dll、SS3DRendererForMuk.dll（SS3DExecutiveForMuk.dll 未做材质路径反编译）。全部为无窗口 Ghidra 12.2 headless 静态结果，未运行客户端；证据 JSON 为 `Docs/recon/a01.json`、`Docs/recon/a07.json`。

## A01 材质块读取、槽位→贴图、透明/双面开关

- **材质块格式（verified）**：marker `0x00F00000` + size `0x5a4`(1444)；payload `u32 texture_num,diffuse,ambient,specular`，`f32 transparency,shine,shine_strength`，10×128B 贴图名（slot n 在 payload+0x1c+128n），128B 材质名（+0x51c），`u32 index`（+0x59c），`u32 flag`（+0x5a0）。样例 `ev_w_santa_yellow.mod` 头：version 2, objects 98, materials 2, meshes 2, bones 96。
- **Geometry 读入（verified）**：`FUN_63005390`（0x63005390）读 0x5a4 字节；只拷贝 4 个字符串：slot1→obj+0x24、slot9→+0xa4、slot8→+0x124、材质名→+0x1a8；`index`→obj+4、`flag`→+0x1a4；+4..+0x20 为 6 个 dword（diffuse…shine_strength）。其余 7 个槽名被 loader 丢弃。
- **Renderer 消费（verified）**：`FUN_640122d0` 以 obj+8 起 0x1a0 字节为 key 做材质池；`FUN_64011f80` 读 key+0x1c / +0x9c / +0x11c（= slot1/9/8）经 `FUN_64013aa0` 取纹理，填三个 12B 描述符（M+0 / +0xc / +0x18）；读 key+0x19c（= MOD flag）设置 M+0x68 / M+0x6c。
- **开关（verified）**：MOD flag `0x100` → M+0x68 bit0 → 绘制时 `SetRenderState(0x16,1)`（CULLMODE NONE，双面），画完恢复 3。flag `0x10000000` → M+0x68 bit1 + 自发光项 =1.0（字段语义名属推断）。flag bit0/1/2 → M+0x6c = `0x2000000|rand` / `0x4000000|rand` / `0x8000000|rand`。`FUN_64003f00` 把 M+0x6c 传给 `FUN_6400ac40`：`0x10000000` → ALPHABLEND=1、SRCALPHA/INVSRCALPHA、ALPHATESTENABLE=1；`0x8000000` → SRCALPHA/ONE；`0x4000000` → ONE/ONE；`0x2000000` → 只走基础分支（基础分支：ALPHABLEND=1、SRC/INVSRC、TEXTUREFACTOR alpha、逐 stage alpha 设置）；`FUN_6400adc0` 画完关 ALPHABLEND/ALPHATEST。贴图侧带 `0x10000000` 标志（TIF 路径设的）也会让材质 M+0x6c 得到该位（`FUN_64011f80`）。
- **贴图绑定（verified）**：`FUN_64005ff0`→`FUN_64006090`：`(**(code **)(*dev + 0xf4))(dev, stage, *(desc+4))` → SetTexture。设备初始化 `FUN_6400d3a0`：stage0 TEXCOORDINDEX=0、COLOROP=MODULATE(TEXTURE,DIFFUSE)；stage1 TEXCOORDINDEX=1、COLOROP=ADD。
- **引用闭合样例**：`ev_w_santa_yellow.mod`：面组 `group_mtl` 等于材质 `index`。
  | 面组/物体 | 材质 index / 名 | flag | 贴图（slot1） | 文件 |
  |---|---|---|---|---|
  | W_229_s（198 顶点/UV，160 面，group_mtl=1） | 1 / W_229_s | 0x1（bit0） | W_santa_s02.tga | w_santa_s02.dds 5584B DXT1 64×128；.tga 24620B 24bit 64×128 |
  | W_228_b（532 顶点/UV，764 面，group_mtl=0） | 0 / W_228_b | 0x101（bit0+bit8） | W_santa02.tga | w_santa02.dds 87512B DXT1 512×256；.tga 393260B 24bit 512×256 |
  W_229_s：仅基础 alpha 分支、背面剔除；W_228_b：仅基础 alpha 分支 + 双面（flag 0x100）。两者 slot8/9 为空、无 0x4000000/0x8000000、无 0x10000000 → 该样例不覆盖 slot8/9、加色混合、ALPHATEST。
- **盲区**：slot1=stage0 属 hypothesis_only（三个描述符的顺序与两 stage 初始化是静态事实，但未追到 stage 实参）；未运行客户端；D3D8 vtable 名字由参数形状推断（原始偏移 +0x50/+0xc8/+0xfc/+0xf4/+0xa8/+0xb0/+0xb8 为静态事实，本机无 d3d8.h）；SetMaterial(+0xa8) 只在 `FUN_64011e80` 命中分支调用，未完全追清。

## A07 TGA/TIF/DDS alpha、颜色键、遮罩、sRGB、UV 阶段、过滤/寻址

- **分支（verified，`FUN_64013670`）**：先试 `.dds` 旁路（`FUN_64010fc0`）；失败按扩展名（.tga/.TGA、.tif/.TIF）走 CPU 解码，不认识的扩展名在末尾补 `.tga`；TGA/TIF 先可做 2 的幂下采样（`_Set2PowValueLess_8`、`FUN_6400b7d0`），再上传（`FUN_64011280`），按小写 basename 入纹理缓存（`FUN_64013aa0`）。
- **TGA（verified）**：`FUN_6400b860`（经 `FUN_6400bc10`）只读 18 字节头 + w×h×3 字节，按位打包成 **16-bit R5G6B5**（`((pbVar1[2]&0xfff8)<<5 | ...)<<3 | (b0>>3)`）；仅 24bit 无压缩真彩，**没有 32bit/RLE/调色板/alpha 路径**，alpha 丢失。TGA 记录 flag 保持 0（不触发 ALPHATEST）。
- **TIF（verified）**：`FUN_6400bd40` 必须存在 ExtraSamples 标签 0x152，否则 `MessageBoxA("TIF file is not 32Bit, %s")` + `swi(3)` 崩溃；要求 BitsPerSample=8、PhotometricInterpretation=2（RGB），否则 "Not Supported Format" / "Error reading tag Bits Per Sample"；分配 ctx+0x620（w*h*4）和 ctx+0x1c（w*h*3），像素拷贝：`dst[2]=src0, dst[1]=src1, dst[0]=src2, dst[3]=src3`。`FUN_6400ba70`：param_2==2 → 16bit（带 4bit alpha 位段的打包：`(r&0xfff0)<<4 | g&0xfff0 | (a&0xf0)<<8 | b>>4`）；param_2==4 → 32bit dword 直拷；两种都行翻转（v-flip）。param_2 来自纹理管理器字段 +0x1c。TIF 记录 flag = **0x10000000** → 材质 M+0x6c 得到该位 → 3D 绘制时 ALPHABLEND=1、SRCALPHA/INVSRCALPHA、ALPHATESTENABLE=1。TGA 上传格式取 manager+0x20，TIF 取 +0x24（**这两个字段谁写入未定位，最终 D3D 格式未证**，hypothesis_only）。
- **DDS（verified 部分）**：`FUN_64010680` 只接受 DXT1/DXT2/DXT3/DXT4/DXT5（0x31545844/325/335/345/355），其余返回 0；`FUN_64010fc0` 以四字节 FourCC 作为 D3D 格式调 CreateTexture（按参数形状推断 +0x50），pool 1；DDS 记录 flag = 0、字段 [4]=[5]=0xffffffff；不做 CPU alpha 处理。未压缩 DDS（RGBA8 等）不被该分支接受。样例两文件都是 DXT1 4×4 块格式，可被第三方解码。
- **颜色键（verified 缺省）**：三处状态设置（`FUN_6400d3a0`、`FUN_6400ac40`、`FUN_6400adc0`、`FUN_6401a356`）均无颜色键 render state / stage state；透明与遮罩只靠 alpha blend / alpha test。
- **sRGB（verified 缺省）**：解码/上传路径（`FUN_6400b860`、`FUN_6400bd40`、`FUN_6400ba70`、`FUN_64010fc0`、`FUN_64011280`）无 gamma/sRGB 转换调用或常量，原始 8bit 值进固定管线（gamma 空间混合）；硬件/驱动显示 gamma 不可静态证明。
- **过滤/寻址（数值 verified，名称 hypothesis_only）**：设备初始化 `FUN_6400d3a0`：stage0 TSS(0x10,0x11,0x12)=(2,2,2)；stage1 TSS(0xd,0xe)=(3,3)；TEXCOORDINDEX(0xb)：stage0=0、stage1=1。2D 设置 `FUN_6401a356`：stage0 TSS(0x10,0x11,0x12)=(2,2,0)、(0xd,0xe)=(3,3)、(0xb)=0、(0x18)=0；alpha test 分支 RS(0xf)=1、RS(0x19)=7、RS(0x18)=0x7f（另一分支 ALPHABLEND + SRC=5/DEST=6）。按 D3D8 枚举名读作：MAG/MIN/MIP 过滤=2（LINEAR）、ADDRESSU/V=3（CLAMP）、TEXCOORDINDEX=0/1、TEXTURETRANSFORMFLAGS=0、ALPHAFUNC=GREATEREQUAL(7)、ALPHAREF=0x7f——名称匹配无本机头文件可核，标 hypothesis_only。3D 材质路径未见逐材质改过滤/寻址；3D 的 ALPHAREF 未见单独写（2D 才有 0x7f）。
- **UV 阶段**：stage0 TEXCOORD 0（纹理×顶点漫反射），stage1 TEXCOORD 1（加色第二纹理）；TEXTURETRANSFORMFLAGS=0 → UV 直通顶点流。
- **"文件可解码" vs "运行时已证明"**：TGA/TIF/DDS 的字节格式与客户端解码代码均已静态定位（这属于"可解码/代码路径"证据）；**运行时帧、GPU 实际状态、最终像素均未观测**（无客户端运行、无 APICapture）。本轮无任何运行时结论。

### 复现入口（研究区只读，未写入）
- scratch：`C:\Users\tk\Desktop\lingxujie\Saved\AgentScratch\a-material\`（`render_dump.txt`、`geom_dump.txt`、`exec_dump.txt`、`geom_mat_read.asm`、`mod_sample.py`、`mod_objects.py`、`Disasm.java`）。样例解析：`py Saved\AgentScratch\a-material\mod_sample.py`。
- 关键 VA：Geometry `FUN_63005390`；Renderer `FUN_64011f80`、`FUN_640122d0`、`FUN_64003f00`、`FUN_6400ac40`、`FUN_6400adc0`、`FUN_64006090`、`FUN_6400d3a0`、`FUN_6401a356`、`FUN_64013670`、`FUN_64013aa0`、`FUN_6400b860`、`FUN_6400bc10`、`FUN_6400bd40`、`FUN_6400ba70`、`FUN_64010680`、`FUN_64010fc0`、`FUN_64011280`。
