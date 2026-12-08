# V3.2 仿真试验包

独立于正式 V3.2 制作版：不改变纸样、不覆盖原 .blend。

- 先阅读中文报告 Markdown 及 3 张对照图。
- 打开 Simulation.blend：00 是轮廓拼接预览，01-03 是头壳，04-07 是耳壳，08 是 Blender 原生布料试验的可播放初始配置。00-07 为已计算的平衡网格，而不是动画缓存或真实样品。
- 所有面料参数及根衬刚度未标定。必须实体试缝确认。
- source/ 中包含实际计算、结果网格与数值报告，可单独复现。模型已在 Blender 5.3.0 打开复核。

![整体轮廓对照](Mochiguman_V3_2_Simulation_Overview.png)

[中文报告](Mochiguman_V3_2_Simulation_Report.md) · [头壳仿真](Mochiguman_V3_2_Head_Simulation.png) · [耳壳仿真](Mochiguman_V3_2_Ear_Simulation.png) · [复现说明](source/README_CN.md)
