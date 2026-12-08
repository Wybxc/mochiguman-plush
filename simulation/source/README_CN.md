# V3.2 复现说明
运行于 source 目录。建议 Python 3.12 + numpy、scipy、Pillow；Blender 5.3 可无插件运行。macOS 将 blender 替换成 /Applications/Blender.app/Contents/MacOS/Blender。若重新生成中文图卡，使用系统 Heiti SC 字体或设置 MOCHI_FONT_REG / MOCHI_FONT_BOLD。

    python -m pip install numpy scipy pillow
    mkdir -p outputs work/results work/render
    python work/run_cases.py
    python work/free_head.py
    python work/native_input.py
    blender -b --factory-startup --python work/native_cloth_test.py
    blender -b --factory-startup --python work/check_intersections_blender.py
    blender -b --factory-startup --python work/build_simulation_blend.py
    python work/make_sim_cards.py

work/mochi_core.py 为未改动的 V3.2 纸样几何核心，mesh_build.py 为相同缝边的仿真采样；equilibrium.py 使用解析梯度和 L-BFGS-B 准静态求解，以每一原平面三角形的无应力尺寸为基准。work/results 中为实际输出，原始 PNG 渲染可按上述 Blender 命令重建。若使用已包含的 NPZ 和 JSON，可从 Blender 可视化步骤开始。
