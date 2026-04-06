#!/usr/bin/env python
"""快速启动脚本 - 演示 Semantic Bridge 核心功能

运行方式（从 semantic-bridge 目录）：
    python scripts/quick_start.py

该脚本演示：
1. 加载字典和映射规则
2. 单一术语映射
3. 批量映射
4. 统计信息
"""

import json
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine import SemanticBridgeEngine
import yaml


def main():
    print("=" * 60)
    print("Semantic Bridge 快速启动演示")
    print("=" * 60)
    print()

    # 初始化引擎
    print("[1] 初始化 Semantic Bridge 引擎...")
    engine = SemanticBridgeEngine()

    # 加载字典
    print("[2] 加载示例字典...")
    engine.load_dictionaries('data/sample_dictionaries')

    # 加载映射规则
    print("[3] 加载映射规则...")
    with open('data/mapping_rules.yaml', 'r', encoding='utf-8') as f:
        rules_data = yaml.safe_load(f)
        engine.mapper.load_rules_from_dict(rules_data)

    print()
    print("=" * 60)
    print("字典系统列表:")
    print("=" * 60)
    systems = engine.dict_manager.get_available_systems()
    for sys_name, count in systems.items():
        print(f"  - {sys_name}: {count} 条术语")

    print()
    print("=" * 60)
    print("映射统计:")
    print("=" * 60)
    # 获取映射规则统计（从 mapper）
    mapper_stats = engine.mapper.get_mapping_stats()
    # 获取请求统计（从 engine）
    request_stats = engine.get_mapping_stats()

    print(f"  总规则数: {mapper_stats['total_rules']}")
    if 'by_type' in mapper_stats:
        for rule_type, count in mapper_stats['by_type'].items():
            print(f"  {rule_type}规则: {count}")
    print(f"  请求统计: 总请求={request_stats['total_requests']}, "
          f"精确匹配={request_stats['exact_matches']}, "
          f"模糊匹配={request_stats['fuzzy_matches']}, "
          f"无匹配={request_stats['no_matches']}")

    print()
    print("=" * 60)
    print("单一术语映射示例:")
    print("=" * 60)

    test_cases = [
        ("B20.9", "icd10", "his"),
        ("心力衰竭", "icd10", "nhc_standard"),
        ("心衰", "hospital_custom", "nhc_standard"),
        ("ALT", "lis", "his_billing"),
    ]

    for term, source, target in test_cases:
        result = engine.map_term(term, source, target)
        print(f"\n  输入: {term} ({source} → {target})")
        if result.get('confidence', 0) > 0:
            print(f"  输出: {result.get('target', 'N/A')} (置信度: {result.get('confidence', 0):.2f}, 方式: {result.get('rule_type', 'N/A')})")
            if result.get('mapping_path'):
                print(f"  映射路径: {' → '.join(result['mapping_path'])}")
        else:
            print("  输出: 无匹配结果")

    print()
    print("=" * 60)
    print("批量映射示例:")
    print("=" * 60)

    # 批量映射：准备术语列表（每项包含 term, source_system, target_system）
    batch_items = [
        {"term": "B20.9", "source_system": "icd10", "target_system": "his"},
        {"term": "心衰", "source_system": "hospital_custom", "target_system": "nhc_standard"},
        {"term": "ALT", "source_system": "lis", "target_system": "his_billing"},
    ]

    batch_results = engine.batch_map(batch_items)

    print(f"\n  批量输入: {len(batch_items)} 条术语")
    print(f"  批量映射结果:")
    for item in batch_results:
        status = "✓" if item.get('confidence', 0) > 0 else "✗"
        print(f"  {status} {item['source']}: ", end="")
        if item.get('confidence', 0) > 0:
            print(f"→ {item['target']} (置信度: {item['confidence']:.2f})")
        else:
            print("无匹配")

    print()
    print("=" * 60)
    print("快速启动演示完成!")
    print("=" * 60)
    print()
    print("更多示例请运行:")
    print("  Python CLI: python scripts/cli_wrapper.py --help")
    print("  Node.js CLI: npx ts-node cli/index.ts --help")
    print("  Web 界面:   npx ts-node api/index.ts  (然后访问 http://localhost:3000)")


if __name__ == '__main__':
    main()
