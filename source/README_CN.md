# V3.2 源文件与复现

无需插件即可使用已有的 Blender 文件。V3.2 将 V3.1 耳壳几何完整整合到同版纸样及手册中。生成使用 Blender 5.3.0；Python 代码中几何以 mm 为单位，Blender 场景以 m 为单位、显示 cm。

## 固定版本重新生成

根目录的独立 `Mochiguman_30cm_V3_2_Blender.py` 可直接在 Blender Scripting 界面运行；终端重建则是：

    blender --background --factory-startup --python Mochiguman_30cm_V3_2_Blender.py -- --out Mochiguman_30cm_V3_2.blend

macOS 可将 blender 替换为 /Applications/Blender.app/Contents/MacOS/Blender。

完整重建（在本 source 目录运行）：

    python3 -m venv .venv
    source .venv/bin/activate
    pip install numpy reportlab pillow pypdf
    python3 rebuild_sources.py
    blender --background --factory-startup --python outputs/Mochiguman_30cm_V3_2_Blender.py -- --out outputs/Mochiguman_30cm_V3_2.blend --render-dir work/render --samples 36
    python3 work/make_preview.py
    python3 work/make_guide.py
    python3 work/verify_vector_outputs.py
    MOCHI_QA=work/blender_reopen.json blender -b outputs/Mochiguman_30cm_V3_2.blend --python work/reopen_blender.py

现有 PDF 已嵌入中文字体；重制 PDF/预览时默认读取 Mac 系统中文字体，可设置 MOCHI_FONT_REG、MOCHI_FONT_BOLD、MOCHI_FONT_INDEX。若重建耳部结构总览图（可选），先用 Poppler 将手册第 3 页渲染为 PNG：

    mkdir -p work/guide-review
    pdftoppm -f 3 -l 3 -r 200 -png outputs/Mochiguman_30cm_V3_2_Chinese_Assembly_Guide.pdf work/guide-review/detail
    python3 work/make_ear_detail.py

## 模型与检查

- `01 ASSEMBLED MOCKUP` 为逐裁片可编辑模型（含 C1/C2 耳片）；`02 STITCH GUIDES`、`03 FLAT PATTERNS` 默认隐藏，展开以看配边、平面布片及 C3 衬片。C3 是柔性根衬纸样及定位线，不是硬质模型骨架。
- `04 CLOSED HEAD`、`04b CLOSED EARS` 是用于检查闭合性的焊合副本，不是新增裁片。实际模型空腔不是 PP 棉量或立耳物理测试值。
- work/mochi_core.py 是唯一当前缝制几何源；draw_patterns.py、make_guide.py 与 Blender 构建脚本共用它。
- geometry_check.json 是全套配边、缝份、展开偏差；ear_check.json 是耳壳及对 V3 非耳部的一致性检查；head_seam_segments.json 是不变的头片逐段配码长度。vector_output_check.json 与 blender_reopen.json 是最终文件复核。check_ears.py 可选传入原 V3 的 mochi_core.py，以复现非耳部比较。

## 仅在修改头型时重新优化

mochi_core_analytic.py、optimize_gore.py、refresh_optimized_data.py 和 gore_optimized.json 仅供重新优化头片，分析初稿不是当前制版源，不应拿它生成耳部纸样。修改 HEAD_HALF、SHOULDER、END_Y、END_Z 或 WAIST 时应同时在分析型与最终核心源同步这些参数。安装 scipy 后运行：

    python3 work/optimize_gore.py
    python3 work/refresh_optimized_data.py
    python3 rebuild_sources.py

改形状后应重新检查耳根、眼睛余量、头身联结、配边与畸变并调整页面布局、尺寸及图文验收条件。未做材料物理仿真或实体试缝。
