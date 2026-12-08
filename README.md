# Mochiguman · 30 cm 毛绒舞台道具

**V3.2 完整制作版** · 为《四叠半》舞台剧自制的约 30 cm 毛绒道具。保留微凹胶囊头、黑白同心圆眼睛、红披风，耳部采用三片式立体填棉耳壳与柔性根衬。

![V3.2 Blender 渲染预览](Mochiguman_30cm_V3_2_Design_Preview.png)

## 文件

| 文件 | 用途 |
| --- | --- |
| [Blender 模型](Mochiguman_30cm_V3_2.blend) | 可编辑三维模型，含分片、缝合线和闭合耳壳检查组 |
| [完整 A4 纸样 PDF](Mochiguman_30cm_V3_2_A4_Cutting_Pattern.pdf) | 14 页、1:1、约 8 mm 缝份（结构裁片） |
| [中文制作手册 PDF](Mochiguman_30cm_V3_2_Chinese_Assembly_Guide.pdf) | 7 页、材料、裁剪数量、缝制与试缝 |
| [SVG 纸样母版](Mochiguman_30cm_V3_2_Pattern_Master.svg) | 17 类全尺寸可编辑纸样 |
| [耳部结构图](Mochiguman_30cm_V3_2_Ear_Detail.png) | 17 mm 最大厚度、填充空间和柔性衬支撑 |
| [Blender 独立生成脚本](Mochiguman_30cm_V3_2_Blender.py) | 不需插件，可重建模型 |
| [制作说明及几何检查](README_CN.md) | V3.2 阅读、打印和使用说明 |
| [源文件与复现](source/README_CN.md) | 三维及纸样共用几何源码、生成脚本和检查报告 |

完整 ZIP 安装/制作包可从仓库的 Releases 页面获取。现版已纳入耳部升级，不必使用旧 C 耳片或额外补充纸样。

## 布料仿真研究（独立于正式制作版）

V3.2 净纸样的第一轮 **35 组准静态布料仿真** 与 Blender Cloth 辅助试验已收录在 [simulation/](simulation/)。

![模拟头壳及耳壳的轮廓拼接对照](simulation/Mochiguman_V3_2_Simulation_Overview.png)

- [中文仿真报告](simulation/Mochiguman_V3_2_Simulation_Report.md)
- [Blender 仿真工程（独立，含原生 Cloth 试验场景）](simulation/Mochiguman_30cm_V3_2_Simulation.blend)
- [头部各压力状态](simulation/Mochiguman_V3_2_Head_Simulation.png) · [耳部填充与根衬对照](simulation/Mochiguman_V3_2_Ear_Simulation.png)
- [复现源码及实际数值结果](simulation/source/README_CN.md) · [完整仿真包](https://github.com/Wybxc/mochiguman-plush/releases/tag/v3.2.0-sim.1)

头壳在中等等效充胀下仍保留胶囊式微凹轮廓，耳壳自由鼓胀后厚度增加，根部支撑对立耳很关键。**材料、PP 棉和 C3 毡片尚未实测标定；没有做整只道具的联立动力学或实体试缝。** 仿真不替换正式 V3.2 纸样。

## 制作状态

- 模型总高约 29.6 cm，头宽 25 cm。
- 全套实裁 33 片；纸样第 10 页为 C1/C2/C3 立体耳。
- 将打印缩放设为 **100% / 实际大小**，先量 50 × 50 mm 校准方格。
- Blender 5.3.0 实际生成、打开并渲染，已核对配边及纸样比例。

**几何设计，未执行材料物理仿真或实体试缝。** 正式制作前请先试缝耳朵和头壳，检查填棉后立耳、轮廓和受力接缝。
