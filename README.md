# Semantic Bridge - 医疗机构语义互操作中间层

## 项目简介

Semantic Bridge 是一个用于医疗机构语义互操作的中间层系统。它在 HIS/LIS/医保/电子病历系统之间构建语义解析桥梁，将各系统的缩写、ICD/医保编码、检验码等标准化为统一概念命名，支持跨系统数据对齐、台账比对和监管上报。

## 功能特性

- **术语字典管理**：支持 ICD-10、医保药品编码、LIS 检验码、院内自定义码四类术语字典，支持别名扩展、动态增删、YAML 导入导出
- **映射规则引擎**：支持精确匹配、模糊匹配（前缀/后缀/包含）、链式映射（多步转换）等多种映射策略，返回置信度和映射路径
- **输入标准化器**：全角转半角、大小写统一、特殊字符移除、空格标准化、中文数字转换、常见医院缩写标准化
- **术语实体提取**：从自由文本（病历描述、医嘱备注）中提取关键术语实体，支持正则匹配（ICD/医保编码格式）和词典匹配，返回实体列表（含原文、标准化词、来源系统、置信度）
- **多端支持**：Python CLI（独立使用）、Node.js CLI（彩色输出）、Web 可视化界面（图表统计）

## 架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         Semantic Bridge                          │
│                    医疗机构语义互操作中间层                        │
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
                  │    Python 核心引擎      │
                  │       src/engine.py      │
                  └───────────┬─────────────┘
                              │
        ┌─────────┬─────────┬─┴─────────┬─────────┐
        ▼         ▼         ▼           ▼         ▼
┌──────────┐┌──────────┐┌──────────┐┌──────────┐┌──────────┐
│  输入     ││  标准化   ││  实体    ││  映射    ││  字典    │
│  标准化器 │→│ normalizer│→│ 提取器   │→│ 规则引擎 │→│  管理器  │
│  normalizer│ │          ││entity_   ││ mapper.py│ │dict_     │
│          ││          ││extractor ││          ││manager   │
└──────────┘└──────────┘└──────────┘└──────────┘└──────────┘
        │
        │  数据流：输入 → 标准化 → 提取 → 映射 → 输出
        ▼
┌─────────────────────────────────────────────────────────────┐
│                       输出结果                                 │
│  { term, source, target, confidence, mapping_path[] }       │
└─────────────────────────────────────────────────────────────┘
```

## 数据流说明

1. **输入**：接收任意格式的术语文本（ICD编码、缩写、全称、混合文本）
2. **标准化**：`InputNormalizer` 将文本转为统一格式（全角→半角、大写→小写、缩写→全称）
3. **提取**：`EntityExtractor` 从标准化文本中提取关键实体（正则匹配编码格式 + 词典匹配）
4. **映射**：`MappingEngine` 按规则将源系统术语映射到目标系统（精确/模糊/链式）
5. **输出**：返回标准化 JSON 结果（含置信度、映射路径、诊断信息）

## API 文档

### 基础信息

- **Base URL**: `http://localhost:3000/api`
- **Content-Type**: `application/json`

### 端点列表

#### 1. 术语映射
```
POST /api/map
```
**请求体**:
```json
{
  "term": "心力衰竭",
  "source": "icd10",
  "target": "his"
}
```
**响应**:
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

#### 2. 获取支持的字典系统
```
GET /api/dict/systems
```
**响应**:
```json
{
  "success": true,
  "data": {
    "systems": ["icd10", "medical_insurance", "lis", "hospital_custom", "nhc_standard", "his_billing"]
  }
}
```

#### 3. 搜索术语
```
GET /api/dict/search?query=心力衰竭&system=icd10
```
**参数**:
- `query` (必需): 搜索关键词
- `system` (可选): 限定字典系统，不指定则搜索所有

**响应**:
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

#### 4. 添加术语
```
POST /api/dict/add
```
**请求体**:
```json
{
  "system": "icd10",
  "code": "I50.9",
  "name": "心力衰竭",
  "aliases": ["心衰", "心功能不全"],
  "category": "循环系统疾病"
}
```
**响应**:
```json
{
  "success": true,
  "message": "术语已添加"
}
```

#### 5. 获取统计信息
```
GET /api/stats
```
**响应**:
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

### 错误响应格式
```json
{
  "success": false,
  "error": "错误描述",
  "code": "ERROR_CODE"
}
```

### 错误码
- `INVALID_TERM`: 无效的术语输入
- `INVALID_SYSTEM`: 无效的系统名称
- `NO_MATCH`: 未找到映射
- `ENGINE_ERROR`: 引擎内部错误

## 目录结构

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

## 快速开始

### 前置依赖

- Python 3.11+
- Node.js 18+

### 安装

**Python 环境**
```bash
pip install -r requirements.txt
```

**Node.js 环境**
```bash
npm install
```

### 快速启动（三种方式）

#### 方式一：Windows 一键示例
```bash
scripts\run_examples.bat
```
运行预置的 10 个示例场景，快速了解系统能力。

#### 方式二：Python 快速演示
```bash
python scripts/quick_start.py
```
展示字典统计、术语映射示例、批量映射功能。

#### 方式三：Node.js CLI
```bash
# 编译 TypeScript
npx tsc

# 术语映射
node dist/cli/index.js map "心力衰竭" --source icd10 --target his

# 字典操作
node dist/cli/index.js dict list
node dist/cli/index.js dict search "心衰"
node dist/cli/index.js dict add --system icd10 --code Z99.9 --name "依赖性医疗护理"

# 统计信息
node dist/cli/index.js stats
```

### Web 界面启动

```bash
# 编译 TypeScript（如未编译）
npx tsc

# 启动 API 服务器
npx ts-node api/index.ts
# 或
node dist/api/index.js

# 访问 http://localhost:3000
```

### 示例输出

#### 术语映射输出示例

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

#### 批量映射输出示例

```bash
$ python scripts/quick_start.py

=== 批量映射示例 ===
术语: 急性心肌梗死 → 目标系统(nhc_standard): 急性心肌梗死 [置信度: 100%] [exact]
术语: 糖尿病 → 目标系统(nhc_standard): 糖尿病 [置信度: 85%] [fuzzy]
术语: ALT → 目标系统(his_billing): 谷丙转氨酶测定 [置信度: 100%] [exact]
术语: 未知术语xyz → 未找到映射
```

#### Web 界面说明

访问 `http://localhost:3000` 后：
1. **术语映射**：在顶部表单输入术语，选择源系统和目标系统，点击「映射」按钮
2. **字典管理**：切换下方 Tab（ICD-10/医保编码/LIS/院内自定义）可查看和搜索各字典
3. **统计图表**：右侧饼图展示映射规则类型分布

## 使用示例

### 术语映射

```bash
# ICD-10 编码映射
python scripts/cli_wrapper.py map "B20.9" --source icd10 --target his

# 缩写标准化
python scripts/cli_wrapper.py map "心衰" --source hospital_custom --target nhc_standard

# LIS 检验码到 HIS 计费
python scripts/cli_wrapper.py map "ALT" --source lis --target his_billing
```

### 字典操作

```bash
# 列出所有字典
python scripts/cli_wrapper.py dict list

# 搜索术语
python scripts/cli_wrapper.py dict search "心力衰竭"

# 添加字典条目
python scripts/cli_wrapper.py dict add --system icd10 --code Z99.9 --name "依赖性医疗护理"
```

### 批量映射

```bash
# 使用 quick_start.py 演示批量映射
python scripts/quick_start.py
```

### 查看统计

```bash
python scripts/cli_wrapper.py stats
```

## 技术栈

- **核心引擎**：Python 3.11+（PyYAML、ruamel.yaml）
- **CLI 工具**：Node.js + TypeScript（Commander.js、Chalk）
- **Web API**：Node.js + Express
- **前端**：原生 HTML/CSS/JavaScript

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
