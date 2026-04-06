"""SemanticBridgeEngine - 语义桥接引擎主类

在 HIS/LIS/医保/电子病历系统之间构建语义解析中间层，
将各系统的缩写、ICD/医保编码、检验码标准化为统一概念命名，
支持跨系统数据对齐、台账比对和监管上报。
"""

import logging
from typing import Any

from src.dict_manager import TerminologyDictManager
from src.entity_extractor import EntityExtractor
from src.mapper import MappingEngine
from src.normalizer import InputNormalizer

logger = logging.getLogger(__name__)


class SemanticBridgeEngine:
    """语义桥接引擎主类

    整合术语字典管理、输入标准化、实体提取、映射规则四大模块，
    提供完整的语义桥接 pipeline。
    """

    def __init__(self, config_path: str | None = None):
        """初始化语义桥接引擎

        Args:
            config_path: 配置文件路径（YAML格式），包含字典路径、映射规则路径等
        """
        self.config_path = config_path
        self.dict_manager = TerminologyDictManager()
        self.normalizer = InputNormalizer()
        self.entity_extractor = EntityExtractor(self.dict_manager)
        self.mapper = MappingEngine()
        self._systems: list[str] = []
        self._stats = {
            "total_requests": 0,
            "exact_matches": 0,
            "fuzzy_matches": 0,
            "no_matches": 0,
        }
        logger.info("SemanticBridgeEngine 初始化完成")

    def load_dictionaries(self, dict_dir: str | None = None) -> None:
        """加载术语字典

        Args:
            dict_dir: 字典目录路径，默认为 data/sample_dictionaries/
        """
        if dict_dir is None:
            dict_dir = "data/sample_dictionaries"
        self.dict_manager.load_from_directory(dict_dir)
        self._systems = self.dict_manager.list_systems()
        logger.info(f"已加载术语字典，系统列表: {self._systems}")

    def map_term(self, term: str, source_system: str, target_system: str) -> dict[str, Any]:
        """映射单个术语

        Args:
            term: 待映射术语
            source_system: 源系统（如 'icd10', 'lis', 'medical_insurance'）
            target_system: 目标系统（如 'his', 'standard'）

        Returns:
            映射结果字典，包含 source, target, mapped_term, confidence, mapping_path
        """
        self._stats["total_requests"] += 1
        result = self.mapper.map(term, source_system, target_system)

        if result.get("confidence", 0) == 1.0:
            self._stats["exact_matches"] += 1
        elif result.get("confidence", 0) > 0:
            self._stats["fuzzy_matches"] += 1
        else:
            self._stats["no_matches"] += 1

        return result

    def normalize_input(self, text: str) -> str:
        """标准化输入文本

        Args:
            text: 原始输入文本

        Returns:
            标准化后的文本
        """
        return self.normalizer.normalize(text)

    def batch_map(
        self, terms_list: list[dict[str, str]]
    ) -> list[dict[str, Any]]:
        """批量映射术语

        Args:
            terms_list: 术语列表，每项包含 term, source_system, target_system

        Returns:
            映射结果列表
        """
        results = []
        for item in terms_list:
            result = self.map_term(
                item["term"], item["source_system"], item["target_system"]
            )
            results.append(result)
        return results

    def pipeline(
        self, text: str, source_system: str, target_system: str
    ) -> dict[str, Any]:
        """完整语义桥接流程

        流程：normalize → extract → map → output

        Args:
            text: 输入自由文本
            source_system: 源系统
            target_system: 目标系统

        Returns:
            包含标准化文本、提取的实体、映射结果的完整输出
        """
        # Step 1: 标准化输入
        normalized_text = self.normalize_input(text)

        # Step 2: 提取实体
        entities = self.entity_extractor.extract_from_text(normalized_text)

        # Step 3: 映射实体
        mapped_entities = []
        for entity in entities:
            mapping_result = self.mapper.map(
                entity["standardized_term"],
                source_system,
                target_system,
            )
            mapped_entities.append(
                {
                    "entity": entity,
                    "mapping": mapping_result,
                }
            )

        # Step 4: 构建输出
        output = {
            "original_text": text,
            "normalized_text": normalized_text,
            "entities": entities,
            "mapped_entities": mapped_entities,
            "source_system": source_system,
            "target_system": target_system,
        }

        return output

    def get_supported_systems(self) -> list[str]:
        """返回支持的系统列表

        Returns:
            支持的系统名称列表
        """
        return self._systems.copy()

    def get_mapping_stats(self) -> dict[str, Any]:
        """返回映射统计信息

        Returns:
            包含请求数、精确匹配数、模糊匹配数、无匹配数的字典
        """
        total = self._stats["total_requests"]
        return {
            "total_requests": total,
            "exact_matches": self._stats["exact_matches"],
            "fuzzy_matches": self._stats["fuzzy_matches"],
            "no_matches": self._stats["no_matches"],
            "exact_rate": (
                self._stats["exact_matches"] / total if total > 0 else 0
            ),
            "fuzzy_rate": self._stats["fuzzy_matches"] / total if total > 0 else 0,
            "no_match_rate": self._stats["no_matches"] / total if total > 0 else 0,
        }
