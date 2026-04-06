#!/usr/bin/env python
"""
API Helper - 供 Node.js API 调用的 Python 封装
将 Python 引擎的功能通过 JSON API 暴露给 Node.js
"""

import sys
import json
import yaml
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine import SemanticBridgeEngine

# 初始化引擎
engine = SemanticBridgeEngine()
_initialized = False


def ensure_initialized():
    global _initialized
    if not _initialized:
        engine.load_dictionaries('data/sample_dictionaries')
        with open('data/mapping_rules.yaml', 'r', encoding='utf-8') as f:
            rules_data = yaml.safe_load(f)
            engine.mapper.load_rules_from_dict(rules_data)
        _initialized = True


def handle_request(method: str, args: dict) -> dict:
    """处理 API 请求"""
    ensure_initialized()

    if method == 'map_term':
        result = engine.map_term(args['term'], args['source'], args['target'])
        return {"success": True, "data": result}

    elif method == 'get_supported_systems':
        systems = engine.get_supported_systems()
        return {"success": True, "data": systems}

    elif method == 'search_dictionary':
        results = engine.dict_manager.search(args.get('query', ''))
        return {"success": True, "data": results}

    elif method == 'add_dictionary_entry':
        engine.dict_manager.add_entry(args['dictionary'], args['entry'])
        return {"success": True}

    elif method == 'get_stats':
        stats = engine.get_mapping_stats()
        dict_stats = engine.dict_manager.get_available_systems()
        stats['dictionaries'] = dict_stats
        return {"success": True, "data": stats}

    else:
        return {"success": False, "error": f"Unknown method: {method}"}


if __name__ == '__main__':
    # 从 stdin 读取请求
    try:
        request = json.loads(sys.stdin.read())
        method = request.get('method', '')
        args = request.get('args', {})

        result = handle_request(method, args)
        print(json.dumps(result, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"success": False, "error": str(e)}, ensure_ascii=False))
        sys.exit(1)