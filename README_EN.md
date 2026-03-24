# Cross-Department Order Social Network Risk Detector

## Project Overview

**Order Social Network Analyzer** - Builds drug co-occurrence networks across departments, uses community detection algorithms to identify "drug social circles," detects abnormal aggregation patterns, and discovers systemic risks in cross-department drug usage. Helps pharmacy departments and medical insurance offices with precise supervision.

## Features

- **Drug Co-occurrence Network Building**: Constructs drug-drug and drug-department relationship networks based on order data
- **Community Detection Algorithm**: Uses Louvain algorithm to identify drug "social circles"
- **Anomaly Detection**: Discovers high-degree abnormal nodes and cross-department abnormal co-occurrence patterns
- **Risk Scoring**: Calculates risk scores (0-100) for each anomaly
- **LLM Report Generation**: Generates readable "drug social reports" with dangerous social circle warnings and regulatory recommendations
- **CLI Interactive Interface**: Supports command-line parameter configuration for flexible analysis

## Tech Stack

- Python 3.8+
- NetworkX - Graph network analysis
- Pandas - Data processing
- OpenAI - LLM report generation
- Rich - CLI output enhancement

## Installation Guide

### Environment Requirements

- Python 3.8 or higher

### Installation Steps

1. Clone the project
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure environment variables (optional, required for LLM report functionality):

```bash
cp .env.example .env
# Edit .env and add your OpenAI API Key
```

## Usage

### Basic Usage

```bash
# Full analysis with mock data
python -m src.cli --input data/mock_orders.csv --format text

# Output JSON format
python -m src.cli --input data/mock_orders.csv --format json --output report.json

# Skip LLM calls, graph analysis only
python -m src.cli --input data/mock_orders.csv --skip-llm
```

### Command Line Parameters

| Parameter | Description |
|-----------|-------------|
| `--input`, `-i` | Input CSV file path (required) |
| `--output`, `-o` | Output report file path (optional, defaults to terminal) |
| `--format`, `-f` | Output format: `text` (text format) or `json` (JSON format), defaults to text |
| `--skip-llm` | Skip LLM calls, perform graph analysis and anomaly detection only |
| `--min-weight` | Minimum co-occurrence threshold, edges below this value will be ignored, defaults to 1 |
| `--verbose`, `-v` | Output detailed log information |
| `--visualize` | Output ASCII art style network topology visualization |
| `--export-gexf` | Export network graph to GEXF format (for Gephi) |
| `--version`, `-V` | Display version information |
| `--help` | Display help information |

### Usage Examples

```bash
# Basic usage - full analysis with mock data
python -m src.cli --input data/mock_orders.csv

# Specify output format and file
python -m src.cli --input data/mock_orders.csv --format json --output report.json

# Skip LLM calls, graph analysis only (suitable for environments without API key)
python -m src.cli --input data/mock_orders.csv --skip-llm

# Set minimum co-occurrence threshold to filter low-frequency co-occurrences
python -m src.cli --input data/mock_orders.csv --min-weight 2

# Output detailed logs
python -m src.cli --input data/mock_orders.csv --verbose

# Output ASCII network topology visualization
python -m src.cli --input data/mock_orders.csv --visualize

# Export network graph to GEXF format (for Gephi)
python -m src.cli --input data/mock_orders.csv --export-gexf output/network.gexf

# Combine multiple parameters
python -m src.cli --input data/mock_orders.csv --visualize --export-gexf output/network.gexf --skip-llm -v
```

## Output Examples

### Terminal Output (text format)

Table-formatted output enhanced with Rich library, featuring color highlighting and risk level indicators:

```
╔══════════════════════════════════════════════════════════════════╗
║      Cross-Department Order Social Network Risk Report          ║
╚══════════════════════════════════════════════════════════════════╝

╭──────────────────────────────────────────────┐
│              Overview                         │
├──────────────────┬─────────────────────────┤
│ Metric           │ Value                   │
├──────────────────┼─────────────────────────┤
│ Total Circles    │ 17                      │
│ High Risk Circles│ 0                       │
│ Total Anomalies  │ 9                       │
│ High Risk        │ 5                       │
│ Network Nodes    │ 20                      │
│ Network Edges    │ 5                       │
└──────────────────┴─────────────────────────┘

╭──────────────────────────────────────────────────────────┐
│                    Anomaly Alerts                          │
├────────┬────────┬─────────────────────────────────┬──────┤
│ Risk   │ Type   │ Description                     │ Score│
├────────┼────────┼─────────────────────────────────┼──────┤
│ ●      │ Cross  │ Aspirin co-used in 11 depts... │ 80   │
│ ●      │ Cross  │ Olanzapine co-used in 7 depts..│ 70   │
│ ●      │ Cross  │ Risperidone co-used in 7 depts.| 70   │
│ ●      │ Cross  │ Levofloxacin co-used in 12... │ 65   │
│ ●      │ Cross  │ Azithromycin co-used in 12...  │ 65   │
└────────┴────────┴─────────────────────────────────┴──────┘

╭──────────────────────────────────────────────────────────┐
│                    Drug Social Circles                     │
├────────┬─────────────────────────┬──────────────────────┤
│ Risk   │ Circle                 │ Main Drugs           │
├────────┼─────────────────────────┼──────────────────────┤
│ ●      │ Neurology Circle        │ Olanzapine, Risperi..│ 55   │
│ ●      │ Cardiology Circle       │ Aspirin, Clopidogrel.│ 50   │
│ ●      │ Antibiotic Circle       │ Levofloxacin, Azithr..│ 45   │
└────────┴─────────────────────────┴──────────────────────┘
```

### JSON Format Output

Use `--format json` parameter to output structured JSON reports:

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
      "label": "Neurology Circle",
      "risk_score": 55.0,
      "drugs": ["Olanzapine", "Risperidone", "Donepezil"],
      "departments": ["Neurology", "Cardiology", "Oncology"]
    }
  ],
  "anomalies": [
    {
      "anomaly_id": "cross_dept_0",
      "anomaly_type": "cross_department",
      "description": "Aspirin co-used in 11 different departments, cross-department abnormal aggregation",
      "risk_score": 80.0,
      "related_drugs": ["Aspirin"]
    }
  ]
}
```

### Network Visualization

Use `--visualize` parameter to output ASCII art style network topology:

```
╔══════════════════════════════════════════════════════════════╗
║              Network Topology Visualization                  ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  ●━━━●  Neurology Circle (3 drugs)  Degree:2.0  Density:0.33 ║
║  │   │                                                    ║
║  ●   ●                                                    ║
║        ┌─────────────────────────────────────┐              ║
║        │ Community Distribution:              │              ║
║        │  ● Neurology Circle: 3 nodes         │              ║
║        │  ● Cardiology Circle: 2 nodes        │              ║
║        │  ● Antibiotic Circle: 2 nodes        │              ║
║        │  ● Other Communities: 13 nodes       │              ║
║        └─────────────────────────────────────┘              ║
║                                                              ║
║  Topology Summary: Components:2, Diameter:3, Avg Path:1.45   ║
╚══════════════════════════════════════════════════════════════╝
```

## Project Structure

```
order-social-network/
├── README.md              # This file
├── requirements.txt       # Dependencies
├── .gitignore            # Git ignore config
├── buymeacoffee.png      # Donation image
├── src/
│   ├── __init__.py
│   ├── data_models.py    # Data models
│   ├── data_generator.py # Mock data generator
│   ├── data_loader.py    # Data loader
│   ├── graph_builder.py  # Network builder
│   ├── community_detector.py  # Community detection
│   ├── anomaly_detector.py    # Anomaly detection
│   ├── llm_reporter.py   # LLM report generator
│   ├── cli.py            # Command-line interface
│   ├── main.py           # Main entry
│   ├── config.py         # Configuration
│   ├── logger.py         # Logging module
│   └── visualizer.py     # Visualization
├── data/
│   └── mock_orders.csv   # Mock data
└── tests/                # Unit tests
```

## Data Format

### Input CSV Format

```csv
order_id,patient_id,department,drug_id,timestamp
O00001,P0001,Cardiology,D001,2024-01-15 09:30:00
O00002,P0001,Cardiology,D002,2024-01-15 09:35:00
```

### Field Description

| Field | Type | Description |
|-------|------|-------------|
| order_id | string | Unique order identifier |
| patient_id | string | Unique patient identifier |
| department | string | Department name |
| drug_id | string | Drug code (format: D001, D002, etc.) |
| timestamp | datetime | Order timestamp |

### Drug Code Reference

The project uses a fixed drug coding system. Examples:

| Drug Code | Drug Name | Category | Main Department |
|-----------|-----------|----------|-----------------|
| D001 | Aspirin | Cardiovascular | Cardiology |
| D002 | Clopidogrel | Antiplatelet | Cardiology |
| D007 | Olanzapine | Antipsychotic | Neurology |
| D011 | Levofloxacin | Antibiotic | Respiratory |
| D015 | Omeprazole | Proton Pump Inhibitor | Gastroenterology |
| D018 | Metformin | Antidiabetic | Endocrinology |

For complete drug list, refer to `DRUGS_DATA` in `src/data_generator.py`.

## Risk Scoring

| Risk Level | Score Range | Description |
|------------|-------------|-------------|
| High Risk | 70-100 | Requires immediate attention and action |
| Medium Risk | 40-69 | Needs further evaluation |
| Low Risk | 0-39 | Routine monitoring |

## License

MIT License
