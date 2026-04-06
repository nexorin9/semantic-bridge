"""MappingEngine - 映射规则引擎

核心映射逻辑，将源系统术语映射到目标系统。
支持：精确匹配、模糊匹配（前缀/后缀/包含）、正则映射、链式映射（多步转换）。
"""

import logging
import re
from difflib import SequenceMatcher
from typing import Any

logger = logging.getLogger(__name__)


class MappingEngine:
    """映射规则引擎

    核心映射逻辑，将源系统术语映射到目标系统。
    映射规则支持：精确匹配、模糊匹配（前缀/后缀/包含）、正则映射、链式映射。
    """

    def __init__(self):
        """初始化映射引擎"""
        self._rules: list[dict[str, Any]] = []
        self._term_index: dict[str, list[dict[str, Any]]] = {}  # term -> rules
        logger.info("MappingEngine 初始化完成")

    def add_mapping_rule(
        self,
        source: str,
        target: str,
        rule_type: str = "exact",
        confidence: float = 1.0,
        source_system: str | None = None,
        target_system: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """添加映射规则

        Args:
            source: 源术语
            target: 目标术语
            rule_type: 规则类型 ("exact", "prefix", "suffix", "contains", "regex", "chain")
            confidence: 置信度 (0.0-1.0)
            source_system: 源系统名称（可选）
            target_system: 目标系统名称（可选）
            metadata: 额外元数据（可选）
        """
        rule = {
            "source": source,
            "target": target,
            "rule_type": rule_type,
            "confidence": confidence,
            "source_system": source_system,
            "target_system": target_system,
            "metadata": metadata or {},
        }
        self._rules.append(rule)

        # 构建索引加速查询
        source_lower = source.lower()
        if source_lower not in self._term_index:
            self._term_index[source_lower] = []
        self._term_index[source_lower].append(rule)

        logger.debug(f"添加映射规则: {source} -> {target} ({rule_type}, {confidence})")

    def _build_rule_index(self) -> None:
        """重新构建规则索引"""
        self._term_index.clear()
        for rule in self._rules:
            source_lower = rule["source"].lower()
            if source_lower not in self._term_index:
                self._term_index[source_lower] = []
            self._term_index[source_lower].append(rule)

    def clear_rules(self) -> None:
        """清空所有映射规则"""
        self._rules.clear()
        self._term_index.clear()
        logger.info("已清空所有映射规则")

    def get_rules(self) -> list[dict[str, Any]]:
        """返回所有映射规则

        Returns:
            映射规则列表
        """
        return self._rules.copy()

    def load_rules_from_dict(self, rules_data: dict[str, Any]) -> None:
        """从字典数据加载映射规则

        Args:
            rules_data: 包含映射规则的字典数据
        """
        mappings = rules_data.get("mappings", [])
        for item in mappings:
            self.add_mapping_rule(
                source=item["source"],
                target=item["target"],
                rule_type=item.get("rule_type", "exact"),
                confidence=item.get("confidence", 1.0),
                source_system=item.get("source_system"),
                target_system=item.get("target_system"),
                metadata=item.get("metadata"),
            )
        logger.info(f"从字典加载了 {len(mappings)} 条映射规则")

    def exact_match(self, term: str, system: str | None = None) -> dict[str, Any] | None:
        """精确匹配

        Args:
            term: 待匹配术语
            system: 系统名称（可选，用于过滤）

        Returns:
            匹配结果，未匹配返回 None
        """
        term_lower = term.lower()
        rules = self._term_index.get(term_lower, [])

        for rule in rules:
            if rule["source"].lower() == term_lower:
                # 系统过滤
                if system and rule.get("source_system") and rule["source_system"] != system:
                    continue
                return {
                    "source": rule["source"],
                    "target": rule["target"],
                    "confidence": rule["confidence"],
                    "rule_type": rule["rule_type"],
                    "mapping_path": [rule["source"], rule["target"]],
                }
        return None

    def fuzzy_match(
        self, term: str, system: str | None = None, threshold: float = 0.6
    ) -> dict[str, Any] | None:
        """模糊匹配

        支持前缀匹配、后缀匹配、包含匹配和相似度匹配。

        Args:
            term: 待匹配术语
            system: 系统名称（可选）
            threshold: 相似度阈值 (0.0-1.0)，默认 0.6

        Returns:
            最佳匹配结果，未匹配返回 None
        """
        term_lower = term.lower()
        best_match: dict[str, Any] | None = None
        best_score = 0.0

        for rule in self._rules:
            source = rule["source"]
            source_lower = source.lower()

            # 系统过滤
            if system and rule.get("source_system") and rule["source_system"] != system:
                continue

            score = 0.0
            matched_type = rule["rule_type"]

            # 前缀匹配
            if term_lower.startswith(source_lower):
                score = len(source) / len(term) if len(term) > 0 else 0
                matched_type = "prefix"

            # 后缀匹配
            elif term_lower.endswith(source_lower):
                score = len(source) / len(term) if len(term) > 0 else 0
                matched_type = "suffix"

            # 包含匹配
            elif source_lower in term_lower:
                score = len(source) / len(term) if len(term) > 0 else 0
                matched_type = "contains"

            # 相似度匹配（编辑距离）
            else:
                similarity = SequenceMatcher(None, term_lower, source_lower).ratio()
                if similarity >= threshold:
                    score = similarity
                    matched_type = "fuzzy"

            if score > best_score and score >= threshold:
                best_score = score
                best_match = {
                    "source": rule["source"],
                    "target": rule["target"],
                    "confidence": rule["confidence"] * score,
                    "rule_type": matched_type,
                    "similarity": score,
                    "mapping_path": [rule["source"], rule["target"]],
                }

        return best_match

    def regex_match(self, term: str, pattern: str, target: str) -> dict[str, Any] | None:
        """正则匹配

        Args:
            term: 待匹配术语
            pattern: 正则表达式模式
            target: 目标术语（可含捕获组引用如 \\1）

        Returns:
            匹配结果，未匹配返回 None
        """
        try:
            match = re.search(pattern, term, re.IGNORECASE)
            if match:
                # 替换捕获组引用
                if match.groups():
                    result = target
                    for i, group in enumerate(match.groups(), 1):
                        result = result.replace(f"\\{i}", group)
                    return {
                        "source": term,
                        "target": result,
                        "confidence": 0.95,
                        "rule_type": "regex",
                        "mapping_path": [term, result],
                    }
                else:
                    return {
                        "source": term,
                        "target": target,
                        "confidence": 0.95,
                        "rule_type": "regex",
                        "mapping_path": [term, target],
                    }
        except re.error as e:
            logger.warning(f"正则表达式错误: {pattern}, {e}")
        return None

    def chain_map(self, term: str, steps: list[dict[str, str]]) -> dict[str, Any]:
        """链式映射

        多步转换，将术语依次通过多个中间形式映射到最终目标。

        Args:
            term: 起始术语
            steps: 映射步骤列表，每项包含 source, target, rule_type

        Returns:
            链式映射结果
        """
        if not steps:
            return {
                "source": term,
                "target": term,
                "confidence": 0.0,
                "rule_type": "none",
                "mapping_path": [term],
            }

        current_term = term
        path = [term]
        total_confidence = 1.0

        for step in steps:
            step_source = step.get("source", current_term)
            step_target = step.get("target", current_term)
            step_type = step.get("rule_type", "exact")
            step_confidence = float(step.get("confidence", 1.0))

            # 如果步骤源与当前术语不匹配，尝试模糊匹配
            if step_source != current_term:
                match_result = self._find_best_match(current_term)
                if match_result and match_result["source"] == step_source:
                    current_term = step_target
                else:
                    # 链式映射中断
                    return {
                        "source": term,
                        "target": current_term,
                        "confidence": total_confidence,
                        "rule_type": "chain_incomplete",
                        "mapping_path": path,
                    }
            else:
                current_term = step_target

            path.append(current_term)
            total_confidence *= step_confidence

        return {
            "source": term,
            "target": current_term,
            "confidence": total_confidence,
            "rule_type": "chain",
            "mapping_path": path,
        }

    def _find_best_match(self, term: str) -> dict[str, Any] | None:
        """查找最佳匹配规则

        Args:
            term: 待匹配术语

        Returns:
            最佳匹配规则，未匹配返回 None
        """
        # 先尝试精确匹配
        exact = self.exact_match(term)
        if exact:
            return exact

        # 再尝试模糊匹配
        return self.fuzzy_match(term, threshold=0.6)

    def map(
        self, term: str, source_system: str, target_system: str
    ) -> dict[str, Any]:
        """主映射方法

        依次尝试：精确匹配 -> 模糊匹配 -> 正则匹配 -> 链式映射

        Args:
            term: 待映射术语
            source_system: 源系统
            target_system: 目标系统

        Returns:
            映射结果字典
        """
        if not term:
            return {
                "source": term,
                "target": term,
                "source_system": source_system,
                "target_system": target_system,
                "confidence": 0.0,
                "rule_type": "none",
                "mapping_path": [],
            }

        # 1. 精确匹配
        exact_result = self.exact_match(term, source_system)
        if exact_result:
            exact_result["source_system"] = source_system
            exact_result["target_system"] = target_system
            return exact_result

        # 2. 模糊匹配
        fuzzy_result = self.fuzzy_match(term, source_system, threshold=0.6)
        if fuzzy_result:
            fuzzy_result["source_system"] = source_system
            fuzzy_result["target_system"] = target_system
            return fuzzy_result

        # 3. 系统过滤后的规则遍历（兜底）
        for rule in self._rules:
            if rule.get("source_system") == source_system:
                # 正则匹配
                if rule["rule_type"] == "regex":
                    regex_result = self.regex_match(term, rule["source"], rule["target"])
                    if regex_result:
                        regex_result["source_system"] = source_system
                        regex_result["target_system"] = target_system
                        return regex_result

                # 链式映射
                if rule["rule_type"] == "chain":
                    chain_result = self.chain_map(term, rule.get("metadata", {}).get("steps", []))
                    if chain_result["confidence"] > 0:
                        chain_result["source_system"] = source_system
                        chain_result["target_system"] = target_system
                        return chain_result

        # 无匹配
        return {
            "source": term,
            "target": term,
            "source_system": source_system,
            "target_system": target_system,
            "confidence": 0.0,
            "rule_type": "none",
            "mapping_path": [term],
        }

    def batch_map(
        self, terms: list[str], source: str, target: str
    ) -> list[dict[str, Any]]:
        """批量映射

        Args:
            terms: 术语列表
            source: 源系统
            target: 目标系统

        Returns:
            映射结果列表
        """
        return [self.map(term, source, target) for term in terms]

    def get_mapping_stats(self) -> dict[str, Any]:
        """获取映射统计信息

        Returns:
            包含规则总数、按类型分布等统计信息
        """
        type_counts: dict[str, int] = {}
        for rule in self._rules:
            rule_type = rule.get("rule_type", "unknown")
            type_counts[rule_type] = type_counts.get(rule_type, 0) + 1

        return {
            "total_rules": len(self._rules),
            "by_type": type_counts,
        }