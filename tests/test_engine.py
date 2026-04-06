"""test_engine.py - SemanticBridgeEngine 集成测试

测试语义桥接引擎的完整功能：
- 引擎初始化与模块整合
- pipeline 完整流程：normalize → extract → map → output
- get_supported_systems 和 get_mapping_stats
- 批量映射
"""

import sys
from pathlib import Path

# 确保 src 目录在 Python 路径中
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine import SemanticBridgeEngine
from src.dict_manager import TerminologyDictManager
from src.mapper import MappingEngine
from src.normalizer import InputNormalizer
from src.entity_extractor import EntityExtractor


class TestSemanticBridgeEngineInit:
    """测试引擎初始化"""

    def test_engine_initialization(self):
        """测试引擎可以正常初始化"""
        engine = SemanticBridgeEngine()
        assert engine is not None
        assert isinstance(engine.dict_manager, TerminologyDictManager)
        assert isinstance(engine.normalizer, InputNormalizer)
        assert isinstance(engine.entity_extractor, EntityExtractor)
        assert isinstance(engine.mapper, MappingEngine)

    def test_engine_initialization_with_config(self):
        """测试带配置路径的初始化"""
        engine = SemanticBridgeEngine(config_path="data/config.yaml")
        assert engine.config_path == "data/config.yaml"

    def test_initial_stats(self):
        """测试初始统计状态"""
        engine = SemanticBridgeEngine()
        stats = engine.get_mapping_stats()
        assert stats["total_requests"] == 0
        assert stats["exact_matches"] == 0
        assert stats["fuzzy_matches"] == 0
        assert stats["no_matches"] == 0


class TestNormalizeInput:
    """测试输入标准化"""

    def test_normalize_fullwidth(self):
        """测试全角转半角（全角转半角后英文会被小写化）"""
        engine = SemanticBridgeEngine()
        # 标准化器依次执行：全角→半角，然后英文小写
        assert engine.normalize_input("ＡＢＣ") == "abc"

    def test_normalize_lowercase(self):
        """测试英文大写转小写"""
        engine = SemanticBridgeEngine()
        assert engine.normalize_input("ABC") == "abc"

    def test_normalize_spaces(self):
        """测试空格标准化（合并连续空格）"""
        engine = SemanticBridgeEngine()
        # normalize_spaces 合并连续空格并去除首尾空格
        assert engine.normalize_input("心  力  衰   竭") == "心力 衰竭"

    def test_normalize_abbreviation(self):
        """测试缩写标准化"""
        engine = SemanticBridgeEngine()
        assert "心力衰竭" in engine.normalize_input("心衰")

    def test_normalize_chinese_numerals(self):
        """测试中文数字转换"""
        engine = SemanticBridgeEngine()
        # 注意：一二三 在 normalize_chinese_numerals 中会被转换为 123
        # 但在完整 normalize 中，缩写标准化可能先执行
        result = engine.normalize_input("一一三")
        assert "113" in result


class TestMapTerm:
    """测试术语映射"""

    def test_map_term_no_match(self):
        """测试无匹配情况"""
        engine = SemanticBridgeEngine()
        result = engine.map_term("未知术语", "icd10", "his")
        assert result["confidence"] == 0.0
        assert result["target"] == "未知术语"

    def test_map_term_updates_stats(self):
        """测试映射更新统计"""
        engine = SemanticBridgeEngine()
        initial_stats = engine.get_mapping_stats()
        engine.map_term("test", "icd10", "his")
        new_stats = engine.get_mapping_stats()
        assert new_stats["total_requests"] == initial_stats["total_requests"] + 1

    def test_map_term_with_exact_match(self):
        """测试精确匹配映射"""
        engine = SemanticBridgeEngine()
        # 添加精确匹配规则
        engine.mapper.add_mapping_rule(
            source="心力衰竭",
            target="心衰-HIS-001",
            rule_type="exact",
            confidence=1.0,
            source_system="icd10",
            target_system="his"
        )
        result = engine.map_term("心力衰竭", "icd10", "his")
        assert result["confidence"] == 1.0
        assert result["target"] == "心衰-HIS-001"
        assert result["rule_type"] == "exact"

    def test_map_term_with_fuzzy_match(self):
        """测试模糊匹配映射"""
        engine = SemanticBridgeEngine()
        engine.mapper.add_mapping_rule(
            source="心力衰竭",
            target="心衰-HIS-001",
            rule_type="exact",
            confidence=1.0,
            source_system="icd10",
            target_system="his"
        )
        # 模糊匹配 "心衰" -> "心力衰竭"
        result = engine.map_term("心衰", "icd10", "his")
        assert result["confidence"] > 0
        assert result["rule_type"] in ["prefix", "contains", "fuzzy"]


class TestPipeline:
    """测试完整 pipeline"""

    def test_pipeline_empty_text(self):
        """测试空文本"""
        engine = SemanticBridgeEngine()
        result = engine.pipeline("", "icd10", "his")
        assert result["original_text"] == ""
        assert result["normalized_text"] == ""
        assert result["entities"] == []

    def test_pipeline_with_entities(self):
        """测试包含实体的文本"""
        engine = SemanticBridgeEngine()
        # 添加映射规则
        engine.mapper.add_mapping_rule(
            source="B20.9",
            target="HIV未明",
            rule_type="exact",
            confidence=1.0,
            source_system="icd10",
            target_system="his"
        )

        # B20.9 是 ICD-10 编码，会被正则提取
        result = engine.pipeline("患者 HIV 感染 B20.9", "icd10", "his")

        assert result["original_text"] == "患者 HIV 感染 B20.9"
        assert result["source_system"] == "icd10"
        assert result["target_system"] == "his"
        assert "entities" in result
        assert "mapped_entities" in result

    def test_pipeline_normalization_flow(self):
        """测试 pipeline 标准化流程"""
        engine = SemanticBridgeEngine()

        # 心衰 是 心力衰竭 的缩写
        result = engine.pipeline("心衰", "icd10", "his")

        # 标准化文本应该包含完整术语
        assert "normalized_text" in result
        assert "entities" in result
        assert "mapped_entities" in result

    def test_pipeline_output_structure(self):
        """测试 pipeline 输出结构"""
        engine = SemanticBridgeEngine()
        result = engine.pipeline("测试文本", "icd10", "his")

        # 验证输出包含所有必需字段
        assert "original_text" in result
        assert "normalized_text" in result
        assert "entities" in result
        assert "mapped_entities" in result
        assert "source_system" in result
        assert "target_system" in result


class TestBatchMap:
    """测试批量映射"""

    def test_batch_map_empty(self):
        """测试空批量映射"""
        engine = SemanticBridgeEngine()
        results = engine.batch_map([])
        assert results == []

    def test_batch_map_single_item(self):
        """测试单条批量映射"""
        engine = SemanticBridgeEngine()
        results = engine.batch_map([
            {"term": "test", "source_system": "icd10", "target_system": "his"}
        ])
        assert len(results) == 1
        assert results[0]["source"] == "test"

    def test_batch_map_multiple_items(self):
        """测试多条批量映射"""
        engine = SemanticBridgeEngine()
        results = engine.batch_map([
            {"term": "test1", "source_system": "icd10", "target_system": "his"},
            {"term": "test2", "source_system": "lis", "target_system": "his"},
            {"term": "test3", "source_system": "medical_insurance", "target_system": "his"},
        ])
        assert len(results) == 3


class TestGetSupportedSystems:
    """测试获取支持的系统列表"""

    def test_empty_systems(self):
        """测试无加载系统时返回空列表"""
        engine = SemanticBridgeEngine()
        systems = engine.get_supported_systems()
        assert systems == []

    def test_after_loading_dictionaries(self):
        """测试加载字典后的系统列表"""
        engine = SemanticBridgeEngine()
        # 创建临时测试字典
        import tempfile
        import yaml
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建测试字典
            test_dict = {
                "entries": [
                    {"code": "A00.1", "name": "霍乱", "aliases": ["霍乱杆菌"]}
                ]
            }
            dict_file = os.path.join(tmpdir, "icd10_test.yaml")
            with open(dict_file, "w", encoding="utf-8") as f:
                yaml.dump(test_dict, f)

            engine.load_dictionaries(tmpdir)
            systems = engine.get_supported_systems()
            assert "icd10_test" in systems


class TestGetMappingStats:
    """测试获取映射统计"""

    def test_initial_stats(self):
        """测试初始统计"""
        engine = SemanticBridgeEngine()
        stats = engine.get_mapping_stats()
        assert stats["total_requests"] == 0
        assert stats["exact_matches"] == 0
        assert stats["fuzzy_matches"] == 0
        assert stats["no_matches"] == 0

    def test_stats_after_exact_match(self):
        """测试精确匹配后的统计"""
        engine = SemanticBridgeEngine()
        engine.mapper.add_mapping_rule(
            source="心力衰竭",
            target="心衰-HIS-001",
            rule_type="exact",
            confidence=1.0,
            source_system="icd10",
            target_system="his"
        )
        engine.map_term("心力衰竭", "icd10", "his")
        stats = engine.get_mapping_stats()
        assert stats["exact_matches"] == 1

    def test_stats_after_no_match(self):
        """测试无匹配后的统计"""
        engine = SemanticBridgeEngine()
        engine.map_term("未知术语", "icd10", "his")
        stats = engine.get_mapping_stats()
        assert stats["no_matches"] == 1

    def test_stats_rates(self):
        """测试统计比率"""
        engine = SemanticBridgeEngine()
        engine.map_term("未知1", "icd10", "his")
        engine.map_term("未知2", "icd10", "his")
        stats = engine.get_mapping_stats()
        assert stats["exact_rate"] == 0.0
        assert stats["no_match_rate"] == 1.0


class TestIntegration:
    """集成测试"""

    def test_full_workflow(self):
        """测试完整工作流"""
        engine = SemanticBridgeEngine()

        # 添加测试规则
        engine.mapper.add_mapping_rule(
            source="心力衰竭",
            target="HF-ICD10-HIS",
            rule_type="exact",
            confidence=1.0,
            source_system="icd10",
            target_system="his"
        )
        engine.mapper.add_mapping_rule(
            source="B20.9",
            target="HIV-未明",
            rule_type="exact",
            confidence=1.0,
            source_system="icd10",
            target_system="his"
        )

        # 1. 测试标准化
        normalized = engine.normalize_input("心衰")
        assert "心力衰竭" in normalized or "心衰" in normalized

        # 2. 测试单条映射
        result = engine.map_term("心力衰竭", "icd10", "his")
        assert result["target"] == "HF-ICD10-HIS"

        # 3. 测试 pipeline
        pipeline_result = engine.pipeline("B20.9 霍乱", "icd10", "his")
        assert "entities" in pipeline_result

        # 4. 验证统计（只验证 map_term 的调用，因为 pipeline 内部调用 mapper.map() 不走 map_term）
        stats = engine.get_mapping_stats()
        assert stats["total_requests"] == 1
        assert stats["exact_matches"] == 1

    def test_engine_with_no_rules(self):
        """测试无规则引擎的基本功能"""
        engine = SemanticBridgeEngine()

        # 标准化仍应工作（先全角→半角，再小写）
        assert engine.normalize_input("ＡＢＣ") == "abc"

        # 映射应返回原始值
        result = engine.map_term("ANY", "any", "any")
        assert result["source"] == "ANY"
        assert result["confidence"] == 0.0

        # pipeline 应正常工作
        pipeline_result = engine.pipeline("test", "test", "test")
        assert pipeline_result["original_text"] == "test"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])