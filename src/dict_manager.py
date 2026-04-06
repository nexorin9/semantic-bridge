"""TerminologyDictManager - 术语字典管理器

管理 ICD-10、医保药品编码、LIS 检验码、院内自定义码等术语字典。
支持从 YAML 文件加载、搜索、动态增删和导出。
"""

import logging
import os
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


class TerminologyDictManager:
    """术语字典管理器

    支持四类字典：
    - ICD-10（国际疾病分类）
    - 医保药品编码
    - LIS 检验码
    - 院内自定义码

    每条字典条目格式：
    {
        "code": str,          # 编码
        "name": str,          # 标准名称
        "aliases": list[str], # 别名列表
        "category": str,      # 分类
        "standard_system": str  # 标准化系统
    }
    """

    def __init__(self):
        """初始化字典管理器"""
        self._dictionaries: dict[str, list[dict[str, Any]]] = {}

    def load_from_directory(self, dir_path: str) -> None:
        """从目录加载所有 YAML 字典文件

        Args:
            dir_path: 字典目录路径，目录下每个 YAML 文件对应一个系统
        """
        dir_path = Path(dir_path)
        if not dir_path.exists():
            logger.warning(f"字典目录不存在: {dir_path}")
            return

        for yaml_file in dir_path.glob("*.yaml"):
            system_name = yaml_file.stem  # 文件名（不含扩展名）作为系统名
            try:
                with open(yaml_file, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                    if data and isinstance(data, dict):
                        # 支持单系统字典文件格式：{system_name: entries[]}
                        # 或直接是 entries[]
                        if any(
                            key in data
                            for key in ["entries", "codes", "items", system_name]
                        ):
                            entries = (
                                data.get("entries")
                                or data.get("codes")
                                or data.get("items")
                                or data.get(system_name)
                            )
                            if entries:
                                self._dictionaries[system_name] = entries
                                logger.info(
                                    f"加载系统 {system_name}: {len(entries)} 条目"
                                )
                        elif isinstance(data, list):
                            # 直接是条目列表
                            self._dictionaries[system_name] = data
                            logger.info(
                                f"加载系统 {system_name}: {len(data)} 条目"
                            )
            except Exception as e:
                logger.error(f"加载字典文件失败 {yaml_file}: {e}")

    def list_systems(self) -> list[str]:
        """返回已加载的系统列表

        Returns:
            系统名称列表
        """
        return list(self._dictionaries.keys())

    def search(
        self, query: str, system: str | None = None
    ) -> list[dict[str, Any]]:
        """搜索术语（模糊匹配 name 和 aliases）

        Args:
            query: 查询字符串
            system: 可选，限定搜索的系统名称

        Returns:
            匹配的条目列表
        """
        query_lower = query.lower().strip()
        if not query_lower:
            return []

        # 如果指定了系统但该系统不存在，返回空列表
        if system and system not in self._dictionaries:
            return []

        results: list[dict[str, Any]] = []
        systems_to_search = (
            [system] if system else self._dictionaries.keys()
        )

        for sys_name in systems_to_search:
            for entry in self._dictionaries.get(sys_name, []):
                # 匹配 name
                name_match = query_lower in entry.get("name", "").lower()
                # 匹配 aliases
                aliases_match = any(
                    query_lower in alias.lower()
                    for alias in entry.get("aliases", [])
                )
                # 匹配 code
                code_match = query_lower in entry.get("code", "").lower()

                if name_match or aliases_match or code_match:
                    result_entry = entry.copy()
                    result_entry["_matched_system"] = sys_name
                    results.append(result_entry)

        return results

    def add_entry(
        self, system: str, code: str, name: str, aliases: list[str] | None = None
    ) -> None:
        """添加字典条目

        Args:
            system: 系统名称
            code: 编码
            name: 标准名称
            aliases: 别名列表
        """
        entry: dict[str, Any] = {"code": code, "name": name}
        if aliases:
            entry["aliases"] = aliases

        if system not in self._dictionaries:
            self._dictionaries[system] = []

        # 检查是否已存在相同编码的条目
        existing = [
            i for i, e in enumerate(self._dictionaries[system])
            if e.get("code") == code
        ]

        if existing:
            # 更新已存在的条目
            self._dictionaries[system][existing[0]].update(entry)
            logger.info(f"更新条目: system={system}, code={code}")
        else:
            # 添加新条目
            self._dictionaries[system].append(entry)
            logger.info(f"添加条目: system={system}, code={code}")

    def get_available_systems(self) -> dict[str, int]:
        """返回已加载的系统及其条目数

        Returns:
            系统名称到条目数的字典
        """
        return {sys: len(entries) for sys, entries in self._dictionaries.items()}

    def remove_entry(self, system: str, code: str) -> bool:
        """删除字典条目

        Args:
            system: 系统名称
            code: 条目编码

        Returns:
            是否成功删除
        """
        if system not in self._dictionaries:
            logger.warning(f"系统不存在: {system}")
            return False

        entries = self._dictionaries[system]
        for i, entry in enumerate(entries):
            if entry.get("code") == code:
                entries.pop(i)
                logger.info(f"删除条目: system={system}, code={code}")
                return True

        logger.warning(f"未找到条目: system={system}, code={code}")
        return False

    def export(self, system: str) -> dict[str, Any] | None:
        """导出字典为 YAML 格式数据

        Args:
            system: 系统名称

        Returns:
            可序列化的字典，失败返回 None
        """
        if system not in self._dictionaries:
            logger.warning(f"系统不存在: {system}")
            return None

        return {
            "system": system,
            "entries": self._dictionaries[system],
            "count": len(self._dictionaries[system]),
        }

    def get_entries(self, system: str) -> list[dict[str, Any]]:
        """获取指定系统的所有条目

        Args:
            system: 系统名称

        Returns:
            条目列表
        """
        return self._dictionaries.get(system, []).copy()

    def get_entry_count(self, system: str | None = None) -> int:
        """获取条目数量

        Args:
            system: 可选，系统名称，为 None 时返回总数

        Returns:
            条目数量
        """
        if system:
            return len(self._dictionaries.get(system, []))
        return sum(len(entries) for entries in self._dictionaries.values())

    def clear(self, system: str | None = None) -> None:
        """清空字典

        Args:
            system: 可选，系统名称，为 None 时清空所有
        """
        if system:
            if system in self._dictionaries:
                self._dictionaries[system] = []
                logger.info(f"清空系统: {system}")
        else:
            self._dictionaries.clear()
            logger.info("清空所有字典")
