# 基于 Keysight ADS 2026 的射频阻抗变换与匹配网络设计

本项目围绕 **2.4 GHz** 工作频点、**50 Ω** 系统特性阻抗与复数负载 **$Z_L = 30 - j40\ \Omega$**（由 $R_L = 30\ \Omega$ 与 $C_L = 1.658\text{ pF}$ 串联构成），完成理论解析推导、**Keysight ADS 2026** 工程搭建与 S 参数仿真、参数灵敏度分析及实验报告编写。

---

## 目录结构

```text
RF/
├── 射频电路设计仿真实验报告.pdf    # 最终实验报告（GDUT 模板，16 页 PDF）
├── 射频电路设计仿真实验.jpg        # 实验任务书原始图片
├── RF_Matching_wrk/                # Keysight ADS 2026 原生仿真工程（含原理图、.ds 数据集与 .dds 显示）
├── report/                         # LaTeX 报告源码与广东工业大学模板样式
│   ├── RF_Matching_Report.tex
│   ├── GDUTReport.sty
│   └── figures/
├── figures/                        # ADS 2026 原生截图（10 张）与 Python 辅助分析图
├── scripts/                        # 理论计算、ADS 工程构建、批处理仿真、截图与绘图脚本
├── results/                        # 理论与仿真指标汇总（theory_summary.json / sim_metrics.json）
├── ads_sim/                        # 独立网表与辅助 S 参数扫描数据集
└── LaTex模板/                      # 原始未修改 LaTeX 模板参考目录
```

---

## 核心理论与仿真结果汇总

- **设计条件**：$f_0 = 2.4\text{ GHz}$，$Z_0 = 50\ \Omega$，$R_L = 30\ \Omega$，$C_L = 1.658\text{ pF}$（$2.4\text{ GHz}$ 下 $Z_L = 30 - j40.00\ \Omega$）

| 网络方案 | 核心参数 | $S_{11}\ (2.4\text{ GHz})$ | $\text{VSWR}\ (2.4\text{ GHz})$ | $-10\text{ dB}$ 匹配带宽 | 相对带宽 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| 原始未匹配负载 | $R_L = 30\ \Omega,\ C_L = 1.658\text{ pF}$ | $-6.02\text{ dB}$ | $3.000$ | 无（全频段 $>-10\text{ dB}$） | $0\%$ |
| **任务 1：L 型集中参数网络** | 串联 $L = 4.277\text{ nH}$ + 并联 $C = 1.083\text{ pF}$ | $-176.11\text{ dB}$ | $1.000$ | $1.926\sim 2.853\text{ GHz}$（$927.2\text{ MHz}$） | $38.63\%$ |
| **任务 2：单支节分布参数网络** | 主线 $d = 75.00^\circ\ (0.2083\lambda)$ + 并联开路支节 $l = 49.10^\circ\ (0.1364\lambda)$ | $-203.07\text{ dB}$ | $1.000$ | $2.123\sim 2.647\text{ GHz}$（$524.2\text{ MHz}$） | $21.84\%$ |

### 主要结论（任务 3 对比与灵敏度分析）

1. **带宽对比**：L 型集中参数匹配网络的 $-10\text{ dB}$ 相对带宽为 **38.63%**，显著宽于单支节分布参数匹配网络的 **21.84%**。
2. **高频可实现性与谐波特性**：单支节分布参数网络基于微带/传输线电长度实现，高频寄生效应可控且具有周期性谐波抑制特征；L 型网络低通拓扑对高次谐波也有抑制，但高频分立电感/电容存在寄生效应限制。
3. **参数灵敏度**：参数扫描显示，串联元件电感 $L$（$\pm 20\%$ 偏差使 $S_{11}$ 升至 $-13.55\text{ dB}$）与串联传输线长度 $d$（$\pm 10\%$ 偏差使 $S_{11}$ 升至 $-12.94\text{ dB}$）对谐振频点与输入电阻变换的影响最为敏感；并联电容 $C$ 与并联开路支节长度 $l$ 主要影响输入电抗补偿，灵敏度相对较低。

---

## ADS 2026 仿真截图预览

<p align="center">
  <img src="figures/ads_dds_task1.png" width="48%" alt="任务1 L型匹配 ADS 数据显示" />
  <img src="figures/ads_dds_task2.png" width="48%" alt="任务2 单支节匹配 ADS 数据显示" />
</p>
<p align="center">
  <img src="figures/ads_dds_task3.png" width="75%" alt="任务3 两种匹配网络宽带对比 ADS 数据显示" />
</p>

---

## 复现说明

1. **打开 ADS 工程**：使用 **Keysight ADS 2026** 打开 `RF_Matching_wrk/`，库 `RF_Matching_lib` 中包含 7 个完整原理图（`Task1_L_Match`、`Task1_Sweep_L`、`Task1_Sweep_C`、`Task2_Stub_Match`、`Task2_Sweep_d`、`Task2_Sweep_l`、`Task3_Compare`）及对应的 `.ds` 数据集和 `.dds` 数据显示窗口。
2. **运行理论与仿真脚本**（需 ADS Python 环境）：
   - `scripts/calc_theory.py`：计算理论匹配参数并导出 `results/theory_summary.json`
   - `scripts/build_ads_workspace.py` / `scripts/build_ads_dds.py`：构建并仿真 ADS 工程与数据显示文件
3. **重新编译实验报告 PDF**（需 XeLaTeX 环境）：
   ```powershell
   cd report
   xelatex -interaction=nonstopmode RF_Matching_Report.tex
   xelatex -interaction=nonstopmode RF_Matching_Report.tex
   ```
