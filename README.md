# 跨科室医嘱社交网络风险检测器

## 项目简介

**Order Social Network Analyzer** - 构建药品跨科室共现网络，用社区发现算法识别「药品社交圈」，检测异常聚集模式，发现跨科室用药的系统性风险，帮助药剂科和医保办精准监管。

## 功能特性

- **药品共现网络构建**：基于医嘱数据构建药品-药品、药品-科室关系网络
- **社区发现算法**：使用 Louvain 算法识别药品「社交圈」
- **异常检测**：发现高度数异常节点、跨科室异常共现模式
- **风险评分**：为每个异常计算风险评分（0-100）
- **LLM 报告生成**：生成可读的「药品社交报告」，包含危险社交圈预警和监管建议
- **CLI 交互界面**：支持命令行参数配置，灵活分析

## 技术栈

- Python 3.8+
- NetworkX - 图网络分析
- Pandas - 数据处理
- OpenAI - LLM 报告生成
- Rich - CLI 美化输出

## 安装指南

### 环境要求

- Python 3.8 或更高版本

### 安装步骤

1. 克隆项目
2. 安装依赖：

```bash
pip install -r requirements.txt
```

3. 配置环境变量（可选，如需 LLM 报告功能）：

```bash
cp .env.example .env
# 编辑 .env 填入您的 OpenAI API Key
```

## 使用方法

### 基本用法

```bash
# 使用模拟数据进行完整分析
python -m src.cli --input data/mock_orders.csv --format text

# 输出 JSON 格式
python -m src.cli --input data/mock_orders.csv --format json --output report.json

# 跳过 LLM 调用，仅做图分析
python -m src.cli --input data/mock_orders.csv --skip-llm
```

### 命令行参数

| 参数 | 说明 |
|------|------|
| `--input`, `-i` | 输入 CSV 文件路径（必需） |
| `--output`, `-o` | 输出报告文件路径（可选，默认输出到终端） |
| `--format`, `-f` | 输出格式：`text`（文本格式）或 `json`（JSON格式），默认 text |
| `--skip-llm` | 跳过 LLM 调用，仅进行图分析和异常检测 |
| `--min-weight` | 最小共现次数阈值，低于此值的边将被忽略，默认 1 |
| `--verbose`, `-v` | 输出详细日志信息 |
| `--visualize` | 输出 ASCII 艺术风格的网络拓扑可视化图 |
| `--export-gexf` | 导出网络图为 GEXF 格式（供 Gephi 使用） |
| `--version`, `-V` | 显示版本信息 |
| `--help` | 显示帮助信息 |

### 使用示例

```bash
# 基本用法 - 使用模拟数据进行完整分析
python -m src.cli --input data/mock_orders.csv

# 指定输出格式和文件
python -m src.cli --input data/mock_orders.csv --format json --output report.json

# 跳过 LLM 调用，仅做图分析（适合无 API 密钥环境）
python -m src.cli --input data/mock_orders.csv --skip-llm

# 设置最小共现次数阈值，过滤低频共现
python -m src.cli --input data/mock_orders.csv --min-weight 2

# 输出详细日志
python -m src.cli --input data/mock_orders.csv --verbose

# 输出 ASCII 网络拓扑可视化
python -m src.cli --input data/mock_orders.csv --visualize

# 导出网络图为 GEXF 格式（供 Gephi 使用）
python -m src.cli --input data/mock_orders.csv --export-gexf output/network.gexf

# 组合使用多个参数
python -m src.cli --input data/mock_orders.csv --visualize --export-gexf output/network.gexf --skip-llm -v
```

## 输出示例

### 终端输出（text 格式）

使用 Rich 库优化后的表格化输出，包含颜色高亮和风险等级标识：

```
╔══════════════════════════════════════════════════════════════════╗
║             跨科室医嘱社交网络风险检测报告                        ║
╚══════════════════════════════════════════════════════════════════╝

╭──────────────────────────────────────────────┐
│              整体概览                         │
├──────────────────┬─────────────────────────┤
│ 指标              │ 数值                    │
├──────────────────┼─────────────────────────┤
│ 药品社交圈总数    │ 17                      │
│ 高风险社交圈      │ 0                       │
│ 检测到异常总数    │ 9                       │
│ 高风险异常        │ 5                       │
│ 网络节点数        │ 20                      │
│ 网络边数          │ 5                       │
└──────────────────┴─────────────────────────┘

╭──────────────────────────────────────────────────────────┐
│                    异常告警                               │
├────────┬────────┬─────────────────────────────────┬──────┤
│ 风险    │ 类型   │ 描述                            │ 评分 │
├────────┼────────┼─────────────────────────────────┼──────┤
│ ●      │ 跨科室 │ 阿司匹林在11个科室被联合使用... │ 80   │
│ ●      │ 跨科室 │ 奥氮平在7个科室被联合使用...    │ 70   │
│ ●      │ 跨科室 │ 利培酮在7个科室被联合使用...   │ 70   │
│ ●      │ 跨科室 │ 左氧氟沙星在12个科室被联合... │ 65   │
│ ●      │ 跨科室 │ 阿奇霉素在12个科室被联合使用...│ 65   │
└────────┴────────┴─────────────────────────────────┴──────┘

╭──────────────────────────────────────────────────────────┐
│                    药品社交圈                             │
├────────┬─────────────────────────┬──────────────────────┤
│ 风险    │ 社交圈                  │ 主要药品              │
├────────┼─────────────────────────┼──────────────────────┤
│ ●      │ 神经内科用药圈           │ 奥氮平, 利培酮, 多奈 │ 55   │
│ ●      │ 心内科用药圈             │ 阿司匹林, 氯吡格雷...│ 50   │
│ ●      │ 抗生素用药圈             │ 左氧氟沙星, 阿奇霉素..│ 45   │
└────────┴─────────────────────────┴──────────────────────┘
```

### JSON 格式输出

使用 `--format json` 参数可输出结构化的 JSON 报告：

```json
{
  "network_stats": {
    "node_count": 20,
    "edge_count": 5,
    "density": 0.026,
    "avg_degree": 0.50,
    "total_cooccurrences": 271
  },
  "summary": {
    "total_circles": 17,
    "high_risk_circles": 0,
    "total_anomalies": 9,
    "high_risk_anomalies": 5
  },
  "social_circles": [
    {
      "circle_id": "community_0",
      "label": "神经内科用药圈",
      "risk_score": 55.0,
      "drugs": ["奥氮平", "利培酮", "多奈哌齐"],
      "departments": ["神经内科", "心内科", "肿瘤内科"]
    }
  ],
  "anomalies": [
    {
      "anomaly_id": "cross_dept_0",
      "anomaly_type": "cross_department",
      "description": "阿司匹林在11个不同科室被联合使用，跨科室异常聚集",
      "risk_score": 80.0,
      "related_drugs": ["阿司匹林"]
    }
  ]
}
```

### 网络可视化

使用 `--visualize` 参数可输出 ASCII 艺术风格的网络拓扑图：

```
╔══════════════════════════════════════════════════════════════╗
║              网络拓扑可视化                                   ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  ●━━━●  神经内科用药圈 (3药品)  度:2.0  密度:0.33          ║
║  │   │                                                    ║
║  ●   ●                                                    ║
║        ┌─────────────────────────────────────┐              ║
║        │ 社区分布:                            │              ║
║        │  ● 神经内科用药圈: 3节点             │              ║
║        │  ● 心内科用药圈: 2节点               │              ║
║        │  ● 抗生素用药圈: 2节点               │              ║
║        │  ● 其他社区: 13节点                  │              ║
║        └─────────────────────────────────────┘              ║
║                                                              ║
║  拓扑摘要: 连通分量:2, 直径:3, 平均路径长度:1.45            ║
╚══════════════════════════════════════════════════════════════╝
```

## 项目结构

```
order-social-network/
├── README.md              # 本文件
├── requirements.txt       # 依赖清单
├── .gitignore            # Git 忽略配置
├── buymeacoffee.png      # 打赏图片
├── src/
│   ├── __init__.py
│   ├── data_models.py    # 数据模型
│   ├── data_generator.py # 模拟数据生成
│   ├── data_loader.py    # 数据加载
│   ├── graph_builder.py  # 网络构建
│   ├── community_detector.py  # 社区发现
│   ├── anomaly_detector.py    # 异常检测
│   ├── llm_reporter.py   # LLM 报告生成
│   ├── cli.py            # 命令行界面
│   ├── main.py           # 主入口
│   ├── config.py         # 配置管理
│   ├── logger.py         # 日志模块
│   └── visualizer.py     # 可视化
├── data/
│   └── mock_orders.csv   # 模拟数据
└── tests/                # 单元测试
```

## 数据格式

### 输入 CSV 格式

```csv
order_id,patient_id,department,drug_id,timestamp
O00001,P0001,心内科,D001,2024-01-15 09:30:00
O00002,P0001,心内科,D002,2024-01-15 09:35:00
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| order_id | string | 医嘱唯一标识 |
| patient_id | string | 患者唯一标识 |
| department | string | 科室名称 |
| drug_id | string | 药品编码（格式如 D001、D002） |
| timestamp | datetime | 医嘱时间 |

### 药品编码说明

项目使用固定的药品编码体系，示例：

| 药品编码 | 药品名称 | 类别 | 主要科室 |
|----------|----------|------|----------|
| D001 | 阿司匹林 | 心脑血管 | 心内科 |
| D002 | 氯吡格雷 | 抗血小板 | 心内科 |
| D007 | 奥氮平 | 抗精神病 | 神经内科 |
| D011 | 左氧氟沙星 | 抗生素 | 呼吸内科 |
| D015 | 奥美拉唑 | 质子泵抑制剂 | 消化内科 |
| D018 | 二甲双胍 | 降糖药 | 内分泌科 |

详细药品列表请参考源代码 `src/data_generator.py` 中的 `DRUGS_DATA`。

## 风险评分说明

| 风险等级 | 分数范围 | 说明 |
|----------|----------|------|
| 高风险 | 70-100 | 需要立即关注和处理 |
| 中风险 | 40-69 | 需要进一步评估 |
| 低风险 | 0-39 | 常规监控 |

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
