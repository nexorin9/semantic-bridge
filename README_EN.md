# Semantic Bridge - Medical Institution Semantic Interoperability Middleware

## Project Overview

Semantic Bridge is a middleware system for semantic interoperability in medical institutions. It builds semantic parsing bridges between HIS/LIS/medical insurance/electronic medical record systems, standardizing abbreviations, ICD/medical insurance codes, and lab codes into unified conceptual naming, supporting cross-system data alignment, ledger comparison, and regulatory reporting.

## Features

- **Term Dictionary Management**: Supports four types of term dictionaries (ICD-10, medical insurance drug codes, LIS test codes, hospital custom codes), with alias expansion, dynamic add/delete, and YAML import/export
- **Mapping Rules Engine**: Supports exact matching, fuzzy matching (prefix/suffix/contains), chain mapping (multi-step conversion), and other mapping strategies, returning confidence scores and mapping paths
- **Input Normalizer**: Full-width to half-width conversion, case normalization, special character removal, space standardization, Chinese number conversion, common hospital abbreviation standardization
- **Term Entity Extraction**: Extracts key term entities from free text (medical record descriptions, order notes), supports regex matching (ICD/medical insurance code formats) and dictionary matching, returns entity lists (original text, standardized term, source system, confidence)
- **Multi-Platform Support**: Python CLI (standalone), Node.js CLI (colored output), Web visualization interface (chart statistics)

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Semantic Bridge                          │
│            Medical Institution Semantic Interoperability          │
└─────────────────────────────────────────────────────────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
┌───────────────┐      ┌───────────────┐      ┌───────────────┐
│   Python CLI  │      │  Node.js CLI  │      │   Web API     │
│ scripts/      │      │    cli/       │      │    api/       │
│ cli_wrapper.py│      │   index.ts    │      │   index.ts    │
└───────┬───────┘      └───────┬───────┘      └───────┬───────┘
        │                       │                       │
        └───────────────────────┼───────────────────────┘
                                ▼
                  ┌─────────────────────────┐
                  │    Python Core Engine   │
                  │       src/engine.py      │
                  └───────────┬─────────────┘
                              │
        ┌─────────┬─────────┬─┴─────────┬─────────┐
        ▼         ▼         ▼           ▼         ▼
┌──────────┐┌──────────┐┌──────────┐┌──────────┐┌──────────┐
│  Input   ││ Normalizer││ Entity   ││ Mapping  ││ Dictionary│
│normalizer│→│          │→│extractor │→│  Engine  │→│ Manager  │
│          ││          ││          ││mapper.py ││dict_     │
│          ││          ││          ││          ││manager   │
└──────────┘└──────────┘└──────────┘└──────────┘└──────────┘
        │
        │  Data Flow: Input → Normalize → Extract → Map → Output
        ▼
┌─────────────────────────────────────────────────────────────┐
│                       Output Result                           │
│  { term, source, target, confidence, mapping_path[] }       │
└─────────────────────────────────────────────────────────────┘
```

## Data Flow

1. **Input**: Receives term text in any format (ICD codes, abbreviations, full names, mixed text)
2. **Normalize**: `InputNormalizer` converts text to unified format (full-width→half-width, uppercase→lowercase, abbreviation→full name)
3. **Extract**: `EntityExtractor` extracts key entities from normalized text (regex matching code formats + dictionary matching)
4. **Map**: `MappingEngine` maps source system terms to target system according to rules (exact/fuzzy/chain)
5. **Output**: Returns standardized JSON result (including confidence, mapping path, diagnostic info)

## API Documentation

### Basic Info

- **Base URL**: `http://localhost:3000/api`
- **Content-Type**: `application/json`

### Endpoints

#### 1. Term Mapping
```
POST /api/map
```
**Request Body**:
```json
{
  "term": "心力衰竭",
  "source": "icd10",
  "target": "his"
}
```
**Response**:
```json
{
  "success": true,
  "data": {
    "term": "心力衰竭",
    "source": "icd10",
    "target": "his",
    "mapped_term": "心力衰竭",
    "confidence": 1.0,
    "mapping_type": "exact",
    "mapping_path": ["icd10 → his"]
  }
}
```

#### 2. Get Supported Dictionary Systems
```
GET /api/dict/systems
```
**Response**:
```json
{
  "success": true,
  "data": {
    "systems": ["icd10", "medical_insurance", "lis", "hospital_custom", "nhc_standard", "his_billing"]
  }
}
```

#### 3. Search Terms
```
GET /api/dict/search?query=心力衰竭&system=icd10
```
**Parameters**:
- `query` (required): Search keyword
- `system` (optional): Limit to specific dictionary system; if not specified, searches all

**Response**:
```json
{
  "success": true,
  "data": [
    {
      "code": "I50.9",
      "name": "心力衰竭",
      "aliases": ["心衰", "心功能不全", "心脏衰竭"],
      "category": "循环系统疾病",
      "standard_system": "nhc_standard"
    }
  ]
}
```

#### 4. Add Term
```
POST /api/dict/add
```
**Request Body**:
```json
{
  "system": "icd10",
  "code": "I50.9",
  "name": "心力衰竭",
  "aliases": ["心衰", "心功能不全"],
  "category": "循环系统疾病"
}
```
**Response**:
```json
{
  "success": true,
  "message": "术语已添加"
}
```

#### 5. Get Statistics
```
GET /api/stats
```
**Response**:
```json
{
  "success": true,
  "data": {
    "dictionaries": {
      "icd10": 10,
      "medical_insurance": 8,
      "lis": 10,
      "hospital_custom": 10
    },
    "mapping_rules": {
      "total": 21,
      "exact": 13,
      "fuzzy": 3,
      "chain": 3,
      "regex": 2
    },
    "engine_status": "ready"
  }
}
```

### Error Response Format
```json
{
  "success": false,
  "error": "Error description",
  "code": "ERROR_CODE"
}
```

### Error Codes
- `INVALID_TERM`: Invalid term input
- `INVALID_SYSTEM`: Invalid system name
- `NO_MATCH`: No mapping found
- `ENGINE_ERROR`: Engine internal error

## Directory Structure

```
semantic-bridge/
├── README.md
├── .gitignore
├── buymeacoffee.png
├── pyproject.toml
├── requirements.txt
├── data/
│   └── sample_dictionaries/
│       ├── icd10_sample.yaml
│       ├── medical_insurance_sample.yaml
│       ├── lis_sample.yaml
│       └── hospital_custom_sample.yaml
├── src/
│   ├── __init__.py
│   ├── engine.py
│   ├── dict_manager.py
│   ├── normalizer.py
│   ├── entity_extractor.py
│   └── mapper.py
├── cli/
│   ├── index.ts
│   └── commands/
├── api/
│   ├── index.ts
│   └── python_bridge.ts
├── web/
│   ├── index.html
│   └── static/
├── scripts/
│   ├── api_helper.py
│   ├── cli_wrapper.py
│   ├── quick_start.py
│   └── run_examples.bat
└── tests/
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+

### Installation

**Python Environment**
```bash
pip install -r requirements.txt
```

**Node.js Environment**
```bash
npm install
```

### Quick Start (Three Methods)

#### Method 1: Windows One-Click Example
```bash
scripts\run_examples.bat
```
Runs 10 preset example scenarios to quickly understand system capabilities.

#### Method 2: Python Quick Demo
```bash
python scripts/quick_start.py
```
Demonstrates dictionary statistics, term mapping examples, and batch mapping functionality.

#### Method 3: Node.js CLI
```bash
# Compile TypeScript
npx tsc

# Term mapping
node dist/cli/index.js map "心力衰竭" --source icd10 --target his

# Dictionary operations
node dist/cli/index.js dict list
node dist/cli/index.js dict search "心衰"
node dist/cli/index.js dict add --system icd10 --code Z99.9 --name "依赖性医疗护理"

# Statistics
node dist/cli/index.js stats
```

### Web Interface Startup

```bash
# Compile TypeScript (if not compiled)
npx tsc

# Start API server
npx ts-node api/index.ts
# or
node dist/api/index.js

# Access http://localhost:3000
```

### Example Output

#### Term Mapping Output Example

```
$ python scripts/cli_wrapper.py map "心衰" --source hospital_custom --target nhc_standard

{
  "success": true,
  "data": {
    "term": "心衰",
    "source": "hospital_custom",
    "target": "nhc_standard",
    "mapped_term": "心力衰竭",
    "confidence": 0.85,
    "mapping_type": "fuzzy",
    "mapping_path": ["hospital_custom → nhc_standard"]
  }
}
```

#### Batch Mapping Output Example

```bash
$ python scripts/quick_start.py

=== Batch Mapping Example ===
Term: 急性心肌梗死 → Target System(nhc_standard): 急性心肌梗死 [Confidence: 100%] [exact]
Term: 糖尿病 → Target System(nhc_standard): 糖尿病 [Confidence: 85%] [fuzzy]
Term: ALT → Target System(his_billing): 谷丙转氨酶测定 [Confidence: 100%] [exact]
Term: 未知术语xyz → No mapping found
```

#### Web Interface Usage

After accessing `http://localhost:3000`:
1. **Term Mapping**: Enter a term in the top form, select source and target systems, click the "Map" button
2. **Dictionary Management**: Switch between tabs below (ICD-10/medical insurance codes/LIS/hospital custom) to view and search each dictionary
3. **Statistics Charts**: Pie chart on the right shows mapping rule type distribution

## Usage Examples

### Term Mapping

```bash
# ICD-10 code mapping
python scripts/cli_wrapper.py map "B20.9" --source icd10 --target his

# Abbreviation standardization
python scripts/cli_wrapper.py map "心衰" --source hospital_custom --target nhc_standard

# LIS test code to HIS billing
python scripts/cli_wrapper.py map "ALT" --source lis --target his_billing
```

### Dictionary Operations

```bash
# List all dictionaries
python scripts/cli_wrapper.py dict list

# Search terms
python scripts/cli_wrapper.py dict search "心力衰竭"

# Add dictionary entry
python scripts/cli_wrapper.py dict add --system icd10 --code Z99.9 --name "依赖性医疗护理"
```

### Batch Mapping

```bash
# Use quick_start.py for batch mapping demo
python scripts/quick_start.py
```

### View Statistics

```bash
python scripts/cli_wrapper.py stats
```

## Tech Stack

- **Core Engine**: Python 3.11+ (PyYAML, ruamel.yaml)
- **CLI Tools**: Node.js + TypeScript (Commander.js, Chalk)
- **Web API**: Node.js + Express
- **Frontend**: Vanilla HTML/CSS/JavaScript

## License

MIT License
