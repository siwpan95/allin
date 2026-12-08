---
name: source2-asset-pipeline
description: "Parse Source 2 (CS2 / Dota 2 / Source 2 games) asset files in pure Python: VPK archives, Binary KV3 v5 blocks, LZ4 block+dict-chain decompression, and meshoptimizer vertex/index codec decoding — down to MeshData with positions/UVs. Use when a task needs to read .vpk / .vmdl_c / .vmat_c / compiled Source 2 containers, extract UVs or vertices from real game data, or verify reconstruction against 'no Python.h / build fails' environments. Includes the five field-proven format pitfalls and the WASM cross-check workflow."
description_zh: "纯 Python 解析 Source 2 资产（VPK / KV3 v5 / LZ4 字典链 / meshopt 解码）+ PBR 渲染交接坑（纹理单元/图集 v 方向/单位换算）"
agent_created: true
---

# Source 2 资产解析全链路（纯 Python）

## 何时用

- 要从 CS2 / Dota 2 等 Source 2 游戏的本地文件里读**世界几何的顶点/UV**
  （`de_xxx.vpk` → `worldnodes/n0_*.vmdl_c`）；
- 要逆向/复刻 Source 2 的**贴图规则**（世界投影 UV、`m_flUvDensity`）；
- 环境里 **PyPI meshoptimizer 编译不出来**（缺 Python.h / 无 VS Build Tools / 沙箱禁 reg.exe）
  时，替代方案 = **npm meshoptimizer WASM + node** 当解码器/对拍 golden。

## 全链路（每层都有坑）

```
*.vpk (VPK v2)  →  vmdl_c 容器(块表)  →  CTRL/MDAT (Binary KV3 v5)  →  meshopt 解码  →  顶点/索引
```

### 0. 环境要点（Windows 沙箱实测）

- 隔离 venv：`python -m venv <dir>`（**managed python 精简版可能没有 venv/pip**；
  用系统 Python 建）。pip 走**清华源**：`-i https://pypi.tuna.tsinghua.edu.cn/simple`。
- `pip install keyvalues3 numpy lz4 zstandard` 全有 wheel；**`meshoptimizer` 是源码包**
  （`Python.h` 缺失时必失败）→ 解码改用：
  ```bash
  npm install meshoptimizer        # 纯 WASM，3 秒装完
  node -e "const M=require('.../meshopt_decoder.cjs'); M.ready.then(()=>{...})"
  # API: decodeVertexBuffer(target, count, size, source)
  #      decodeIndexBuffer(target, count, size, source)  /  decodeIndexSequence(...)
  # 编码器（造对拍夹具用）： meshopt_encoder.js 的 encodeVertexBuffer/encodeIndexBuffer
  ```
  WASM 解码器**只解不编**——要 golden 就用编码器编码再解，或对拍我方解码器 vs WASM 解码器输出。

### 1. VPK（Valve Pak）

- 头：magic `0x55AA1234` + 版本(1/2) + tree_size；v2 头 28 字节；数据区起点 = 头长 + tree_size。
- 目录树：`ext\0 (dir\0 (name\0 [crc u32, preload u16, arch u16, off u32, len u32, 0xFFFF] preload_data)* \0)* \0`。
- **坑①：根目录 / 无扩展名用单个空格 `" "` 占位**（ValvePak `Package.Space`）——
  空字符串是层级分隔符，别当目录名。
- `arch == 0x7FFF` → 数据在本文件；否则在 `xxx_<idx:03d>.vpk`。

### 2. vmdl_c 容器 + KV3 v5

- 头 16 字节：`file_size u32, hdr_ver u16(==12), ver u16, block_offset u32, block_count u32`。
- **坑②：块表位置 = `8 + block_offset`**（VRF 的 `Position += blockOffset - 8`——
  blockOffset 从"头 8 字节之后"起算；直接当绝对偏移会错）。
- 块表 12 字节/条：`fourcc[4] + rel_offset u32(相对本字段起点) + size u32`。
- **CTRL 块 = Binary KV3 v5**（magic `05 33 56 4B` = `\x053VK`），含
  `embedded_meshes[].m_vertexBuffers[]`：`m_nBlockIndex / m_nElementCount /
  m_nElementSizeInBytes / m_bMeshoptCompressed / m_inputLayoutFields[]`
  （`m_pSemanticName` / `m_Format`(DXGI) / `m_nOffset` / `m_szShaderSemantic`）。
- **坑③：KV3 "LZ4" 是 LZ4 block + 64KB 字典链，不是 LZ4 frame！**
  - 每块解码时把已解压历史**末 64KB** 当字典前缀，块内 offset 可回溯进字典；
  - 官方 `LZ4_decompress_safe(src, dst, cap, dict)` 语义；Python 侧
    `lz4.block.decompress(src, cap, dict=dict_bytes)`；
  - 纯 Python 解码要支持**字典跨界**（匹配起点在字典内、尾部落在本次输出）。
- KV3 v5 值类型流：每值 1 字节 type（高位 0x80 → 再读 1 字节 specifier；
  **v5 的 specifier 字节直接是 Flag 枚举值** resource=1 … entity_name=6）。
  v5 的 `__init__` 解析顺序（magic 后）：`format GUID 16B / u32 method / u16 dict /
  u16 frame(16384) / u32 bytes0 / u32 int0 / u32 double0 / u32 types_size,u16,u16 /
  u32 ×4 / u32 block_count / u32 block_total / u32 short0 / u32 n_block_sizes(=u32//2) /
  (u32,u32)×2 / (u32)×8`。
- `R16G16_SNORM`（DXGI 37）是 **int16/32767 语义**（不是 half float！）——CS2 的
  `LowPrecisionUv = R16G16_SNORM` 实测钉死。

### 3. meshopt codec（解码）

- 流首字节：顶点 `0xa1`（0xa0|version=1）、索引 `0xe1`。
- 顶点流 = `[header][每块 ≤256 顶点的编码数据...][tail]`；v1 的 tail =
  **末顶点**(vertex_size 字节) + **channels**(vertex_size/4 字节，1 字节/4 字节组：
  高 4 位 XOR 旋转、低 2 位编码类型 0=u8 差/1=u16 差/2=u32 XOR/3=非法)。
- **坑④：索引 codec 输出按旋转后三角形**——解码输出与原始 index 数组**不逐字节相等**
  （三角形集合相等、内序旋转）。写对拍断言要用"集合比对"，或直接以 WASM 解码输出为 golden。
- meshopt 官方 C++ 源：`src/vertexcodec.cpp` / `src/indexcodec.cpp`（MIT），
  **标量路径**（`decodeBytesGroup`/`decodeBytes`/`decodeDeltas4`/`decodeVertexBlock`）
  是纯 Python 移植的唯一正确参照；SIMD 路径只影响性能不影响输出。
- 移植自检：WASM 对拍 + **真实地图块复核**（真实流能解出正确几何才算过）。

## 与渲染端交接的坑（pyglet）

- **坑⑤：pyglet `ImageData` 上传后，数据第 0 行在 GL 的 v 小侧**（探针：渲染红/绿
  双行图集 readPixels 实测）。图集矩形计算 `v0 = row/rows`（不是 `1-(row+1)/rows`）——
  按"图片直觉"写会让**多格图集整体错格**（症状：材质张冠李戴）。
- **坑⑥（多纹理必踩）：`Texture.bind()` 默认参数是 unit 0**，且内部自己
  `glActiveTexture`——外面先 `glActiveTexture(GL_TEXTURE1)` 再无参 `bind()` 会被
  **拽回 unit 0**：多张纹理全叠在一起（后绑覆盖前绑、其余单元空 → 采样黑/张冠李戴）。
  正确姿势：**`tex.bind(0/1/2)` 把单元号交给它**。（症状与坑⑤类似但成因不同；
  分不清时用临时 `u_dbg` 逐分量可视化：单张正常其余全黑 → 锁定采样层而非光照。）
- 图集格内平铺要在**片元**里 `fract(uv)`（顶点侧 fract 会跨缝撕裂）；
  sampler 用 CLAMP + 无 mip（fract 处导数无意义）。
- **单位换算陷阱**：若把真实游戏数据的"贴图密度"直接搬到自建世界（如 96~176
  units/tile），先查**单位口径**——Source 系是**英寸**（160 英寸 ≈ 4.06 米），
  米制世界要 ÷32 等比缩放（3.0~5.5 米/贴图），否则一张 128px 贴图铺上百米，
  法线/视差细节全被稀释。

## 对拍/验证工作流（可信度来源）

1. **独立实现对拍**：KV3/LZ4 用 `keyvalues3` py 库 + `lz4` 库；meshopt 用官方 WASM。
   对拍跑**真实文件**（32+ 个 CTRL 块 / 285KB 顶点流级），不是只跑合成用例。
2. **铁证校验**：解码出的顶点**包围盒 == MDAT 的 `m_vMinBounds/m_vMaxBounds`**
   （一字不差）——这是"解码链路全对"的最强单点证据。
3. **CI 夹具**：WASM 编码 → WASM 解码输出固化为 golden hex（测试内嵌），
   无需 node/网络就能回归"与官方逐字节一致"。
4. **UV 规则统计**：逐三角形解面内梯度 ∇u/∇v（Gram 2×2），统计
   `|cos(∇u,∇v)|`（投影≈0）、`1/|∇u|`（world units per UV）、方向 mod 90°
   （轴对齐）；真实 CS2 dust 实测：|cos| 中位 0.035、密度多档双峰、轴对齐 ~42%。

## 合规红线

- **只读用户本地游戏文件**；仓库/产物**零资产、零再分发**；工具不做"导出分发"。
- 复刻产物用程序化几何/纹理；格式知识记账到 MIT 来源（ValveResourceFormat /
  ValvePak / keyvalues3 / meshoptimizer），实现为自持重写。
