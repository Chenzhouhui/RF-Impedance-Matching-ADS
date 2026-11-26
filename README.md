# 基于 Keysight ADS 2026 的射频阻抗变换与匹配网络设计

本项目围绕 **2.4 GHz** 工作频点、**50 Ω** 系统参考阻抗与复数负载 **$Z_L \approx 30 - j40\ \Omega$**（由 $R_L = 30\ \Omega$ 与 $C_L = 1.658\text{ pF}$ 串联构成），完成了理论解析推导、**Keysight ADS 2026** 原生工程搭建、S 参数与参数扫描调谐仿真，以及广东工业大学模板实验报告编写。

---

## 目录结构

```text
RF/
├── 射频电路设计仿真实验报告.pdf    # 最终实验报告（GDUT 模板，16 页 PDF）
├── 射频电路设计仿真实验.jpg        # 实验任务书原始图片
├── RF_Matching_wrk/                # Keysight ADS 2026 原生仿真工程（7 个原理图、.ds 数据集与 .dds 显示）
├── report/                         # LaTeX 报告源码与广东工业大学模板样式
│   ├── RF_Matching_Report.tex
│   ├── GDUTReport.sty
│   └── figures/
├── figures/                        # ADS 2026 原生运行截图（原理图 + Data Display）与辅助分析图
├── scripts/                        # 理论计算、ADS 工程自动构建、批处理仿真、截图与绘图脚本
├── results/                        # 理论与仿真指标汇总（theory_summary.json / sim_metrics.json）
├── ads_sim/                        # 独立网表与高精度双精度参数扫描数据集
└── LaTex模板/                      # 原始未修改 LaTeX 模板参考目录
```

---

## 核心理论与 ADS 2026 仿真结果汇总

- **设计条件**：中心频率 $f_0 = 2.4\text{ GHz}$，系统参考阻抗 $Z_0 = 50\ \Omega$，串联负载 $R_L = 30\ \Omega$、$C_L = 1.658\text{ pF}$（在 $2.4\text{ GHz}$ 处 $Z_L = 30.000 - j39.997\ \Omega$），扫频范围 $1.0 \sim 4.0\text{ GHz}$（步长 $1\text{ MHz}$）。

| 网络方案 | 原理图元件参数（@ 2.4 GHz） | 2.4 GHz S11 | 2.4 GHz 输入阻抗 Zin | VSWR | -10 dB 匹配频段与带宽 | 相对带宽 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 原始未匹配负载 | `RL = 30 Ω`, `CL = 1.658 pF` | `-6.021 dB` | `30.000 - j39.997 Ω` | `3.000` | 无（全程 `> -10 dB`） | `0%` |
| **任务 1：集总 L 型匹配网络** | 串联电感 `Lm = 4.2767 nH` + 并联电容 `Cm = 1.0829 pF` | `-101.238 dB` | `50.000 + j0.000 Ω` | `1.000` | `1.926 ~ 2.853 GHz`（`927.2 MHz`） | `38.63%` |
| **任务 2：传输线单支节匹配网络** | 主线 `d = 75.00° (0.2083λ)` + 并联开路支节 `l = 49.10° (0.1364λ)` | `-81.221 dB` | `50.000 + j0.008 Ω` | `1.000` | `2.123 ~ 2.647 GHz`（`524.2 MHz`） | `21.84%` |

> 注：上表与实验报告均采用 ADS 2026 原理图工程量化精度（`4.2767 nH / 1.0829 pF` 与 `75.00° / 49.10°`）的实测 Marker 读数，远优于中心频率 $|S_{11}| < -20\text{ dB}$ 的指标要求；双精度未舍入理论参数下的网表验证数据保存在 `results/sim_metrics.json`。

### 主要结论（任务 3 对比与参数调谐分析）

1. **带宽与频率选择性对比**：集总参数 L 型低通匹配网络的 `-10 dB` 工作带宽（`927.2 MHz`，相对带宽 `38.63%`）约为传输线单支节匹配网络（`524.2 MHz`，相对带宽 `21.84%`）的 **1.77 倍**，通带更宽缓；单支节网络频率选择性更强，在高频段因 `49.10°` 开路支节趋近 $\lambda/4$ 短路谐振点（`4.40 GHz` 处全反射）而快速截止。
2. **工程应用特点**：集总 L 型网络尺寸小巧、带宽较宽、便于调谐，适用于数 GHz 以下射频前端或片上/贴片电路；单支节分布参数网络无需分立元件、功率容量高、加工一致性好，适用于微波与毫米波微带电路。
3. **参数灵敏度规律**：
   - **任务 1（L 型网络）**：串联电感 $L_m$ 偏移 $\pm 20\%$ 时，谐振中心在 `2.744 ~ 2.144 GHz` 大幅漂移，`2.4 GHz` 处 $S_{11}$ 恶化至 `-13.55 dB`；并联电容 $C_m$ 偏移 $\pm 20\%$ 时中心频率基本保持在 `2.385 ~ 2.400 GHz`，`2.4 GHz` 处 $S_{11}$ 为 `-21.79 dB`，且增大 $C_m$ 会使带宽单调收窄。
   - **任务 2（单支节网络）**：增大主线 $d$ 或开路支节 $l$ 均使谐振频率向低频偏移；主线 $d$ 偏离 $\pm 10^\circ$（`65° ~ 85°`）主要破坏导纳实部对准（`2.4 GHz` 处 $S_{11} = -12.94\text{ dB}$）；开路支节 $l$ 偏离 $\pm 10^\circ$（`39.10° ~ 59.10°`）不仅使 `2.4 GHz` 处 $S_{11}$ 恶化至 `-15.47 dB / -12.04 dB`，还会因 $\tan(\beta l)$ 斜率变陡使带宽从 `641.2 MHz` 急剧压缩至 `371.9 MHz`。

---

## ADS 2026 仿真截图预览

<p align="center">
  <img src="figures/ads_dds_task1.png" width="49%" alt="任务1 L型匹配 ADS 数据显示" />
  <img src="figures/ads_dds_task2.png" width="49%" alt="任务2 单支节匹配 ADS 数据显示" />
</p>
<p align="center">
  <img src="figures/ads_dds_task3.png" width="78%" alt="任务3 三种电路同坐标系宽带对比 ADS 数据显示" />
</p>

---

## 复现说明

1. **打开 ADS 2026 工程**：使用 **Keysight ADS 2026** 直接打开 `RF_Matching_wrk/`，库 `RF_Matching_lib` 内含 7 个完整原理图（`Task1_L_Match`、`Task1_Sweep_L`、`Task1_Sweep_C`、`Task2_Stub_Match`、`Task2_Sweep_d`、`Task2_Sweep_l`、`Task3_Compare`）及对应的数据集与 `.dds` 数据显示窗口。
2. **运行理论计算与 ADS 自动化脚本**：
   ```powershell
   # 理论参数与带宽解析计算（标准 Python + NumPy 即可运行）
   python scripts/calc_theory.py

   # 使用 Keysight ADS Python 环境重建工作空间与 Data Display（可选）
   & "C:\Program Files\Keysight\ADS2026\tools\python\python.exe" scripts/build_ads_workspace.py
   & "C:\Program Files\Keysight\ADS2026\tools\python\python.exe" scripts/build_ads_dds.py
   ```
3. **重新编译实验报告 PDF**（需 XeLaTeX 环境）：
   ```powershell
   cd report
   xelatex -interaction=nonstopmode RF_Matching_Report.tex
   xelatex -interaction=nonstopmode RF_Matching_Report.tex
   Copy-Item -Force RF_Matching_Report.pdf ..\射频电路设计仿真实验报告.pdf
   ```
