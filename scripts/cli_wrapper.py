#!/usr/bin/env python
"""CLI Wrapper - 独立 Python CLI 入口

提供 map / dict / stats 三个子命令，通过 argparse 实现，
调用 SemanticBridgeEngine，输出纯 JSON 格式（无日志污染 stdout）。

用法示例：
    python scripts/cli_wrapper.py map "心力衰竭" --source icd10 --target his
    python scripts/cli_wrapper.py dict list
    python scripts/cli_wrapper.py dict search "心衰"
    python scripts/cli_wrapper.py dict add --system icd10 --code A01.1 --name "霍乱"
    python scripts/cli_wrapper.py stats
"""

import argparse
import json
import logging
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine import SemanticBridgeEngine
import yaml

# 禁用所有 logging 输出，避免污染 stdout
logging.basicConfig(level=logging.CRITICAL)
logging.disable(logging.CRITICAL)


def _get_engine() -> SemanticBridgeEngine:
    """初始化并返回单例引擎实例"""
    engine = SemanticBridgeEngine()
    engine.load_dictionaries('data/sample_dictionaries')
    with open('data/mapping_rules.yaml', 'r', encoding='utf-8') as f:
        rules_data = yaml.safe_load(f)
        engine.mapper.load_rules_from_dict(rules_data)
    return engine


def handle_map(args: argparse.Namespace) -> None:
    """处理 map 子命令"""
    engine = _get_engine()
    result = engine.map_term(args.term, args.source, args.target)
    print(json.dumps(result, ensure_ascii=False))


def handle_dict_list(_args: argparse.Namespace) -> None:
    """处理 dict list 子命令"""
    engine = _get_engine()
    systems = engine.dict_manager.get_available_systems()
    print(json.dumps({"success": True, "data": systems}, ensure_ascii=False))


def handle_dict_search(args: argparse.Namespace) -> None:
    """处理 dict search 子命令"""
    engine = _get_engine()
    results = engine.dict_manager.search(args.query, system=args.system)
    print(json.dumps({"success": True, "data": results}, ensure_ascii=False))


def handle_dict_add(args: argparse.Namespace) -> None:
    """处理 dict add 子命令"""
    engine = _get_engine()
    engine.dict_manager.add_entry(
        system=args.system,
        code=args.code,
        name=args.name,
        aliases=args.aliases if args.aliases else None,
    )
    print(json.dumps({"success": True, "message": f"Entry added to {args.system}"}, ensure_ascii=False))


def handle_stats(_args: argparse.Namespace) -> None:
    """处理 stats 子命令"""
    engine = _get_engine()
    stats = engine.get_mapping_stats()
    dict_stats = engine.dict_manager.get_available_systems()
    stats["dictionaries"] = dict_stats
    print(json.dumps({"success": True, "data": stats}, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(
        prog='cli_wrapper.py',
        description='Semantic Bridge CLI - 医疗机构语义互操作中间层命令行工具',
    )

    subparsers = parser.add_subparsers(dest='command', help='子命令')

    # map 子命令
    map_parser = subparsers.add_parser('map', help='映射单个术语')
    map_parser.add_argument('term', help='待映射术语')
    map_parser.add_argument('--source', required=True, help='源系统（如 icd10, lis, medical_insurance）')
    map_parser.add_argument('--target', required=True, help='目标系统（如 his, nhc_standard, hospital_drug）')
    map_parser.set_defaults(handler=handle_map)

    # dict 子命令组
    dict_parser = subparsers.add_parser('dict', help='字典管理')
    dict_subparsers = dict_parser.add_subparsers(dest='dict_command', help='字典子命令')

    # dict list
    dict_list_parser = dict_subparsers.add_parser('list', help='列出所有字典')
    dict_list_parser.set_defaults(handler=handle_dict_list)

    # dict search
    dict_search_parser = dict_subparsers.add_parser('search', help='搜索术语')
    dict_search_parser.add_argument('query', help='搜索关键词')
    dict_search_parser.add_argument('--system', help='限定搜索的系统')
    dict_search_parser.set_defaults(handler=handle_dict_search)

    # dict add
    dict_add_parser = dict_subparsers.add_parser('add', help='添加字典条目')
    dict_add_parser.add_argument('--system', required=True, help='系统名称')
    dict_add_parser.add_argument('--code', required=True, help='编码')
    dict_add_parser.add_argument('--name', required=True, help='标准名称')
    dict_add_parser.add_argument('--aliases', nargs='*', help='别名列表')
    dict_add_parser.set_defaults(handler=handle_dict_add)

    # stats 子命令
    stats_parser = subparsers.add_parser('stats', help='显示统计信息')
    stats_parser.set_defaults(handler=handle_stats)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    handler = getattr(args, 'handler', None)
    if handler is None:
        parser.print_help()
        sys.exit(0)

    try:
        handler(args)
    except Exception as e:
        print(json.dumps({"success": False, "error": str(e)}, ensure_ascii=False))
        sys.exit(1)


if __name__ == '__main__':
    main()