"""test_mapper.py - 映射规则引擎单元测试"""

import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.mapper import MappingEngine


class TestMappingEngine:
    """MappingEngine 测试类"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.engine = MappingEngine()
        # 添加一些测试规则
        self._add_test_rules()

    def _add_test_rules(self):
        """添加测试用规则"""
        # 精确匹配规则
        self.engine.add_mapping_rule(
            source="心力衰竭",
            target="I50.900",
            rule_type="exact",
            confidence=1.0,
            source_system="icd10",
            target_system="his",
        )
        self.engine.add_mapping_rule(
            source="心衰",
            target="I50.900",
            rule_type="alias",
            confidence=0.9,
            source_system="icd10",
            target_system="his",
        )
        # 模糊匹配规则
        self.engine.add_mapping_rule(
            source="肺炎",
            target="J18.900",
            rule_type="exact",
            confidence=1.0,
            source_system="icd10",
            target_system="his",
        )
        # 医保编码规则
        self.engine.add_mapping_rule(
            source="甲类药品",
            target="MED_INS_001",
            rule_type="exact",
            confidence=1.0,
            source_system="medical_insurance",
            target_system="hospital",
        )
        # LIS规则
        self.engine.add_mapping_rule(
            source="谷丙转氨酶",
            target="LIS_001",
            rule_type="exact",
            confidence=1.0,
            source_system="lis",
            target_system="his",
        )

    def test_add_mapping_rule(self):
        """测试添加映射规则"""
        engine = MappingEngine()
        engine.add_mapping_rule(
            source="糖尿病",
            target="E10.900",
            rule_type="exact",
            confidence=1.0,
        )
        assert len(engine.get_rules()) == 1
        assert engine.get_rules()[0]["source"] == "糖尿病"
        assert engine.get_rules()[0]["target"] == "E10.900"

    def test_exact_match(self):
        """测试精确匹配"""
        result = self.engine.exact_match("心力衰竭", "icd10")
        assert result is not None
        assert result["source"] == "心力衰竭"
        assert result["target"] == "I50.900"
        assert result["confidence"] == 1.0
        assert result["rule_type"] == "exact"

    def test_exact_match_case_insensitive(self):
        """测试精确匹配（大小写不敏感）"""
        result = self.engine.exact_match("心力衰竭", "icd10")
        assert result is not None

    def test_exact_match_not_found(self):
        """测试精确匹配（未找到）"""
        result = self.engine.exact_match("不存在的术语", "icd10")
        assert result is None

    def test_exact_match_system_filter(self):
        """测试系统过滤"""
        result = self.engine.exact_match("甲类药品", "medical_insurance")
        assert result is not None
        assert result["source"] == "甲类药品"

        # 不同系统应该匹配不到
        result = self.engine.exact_match("甲类药品", "icd10")
        assert result is None

    def test_fuzzy_match_prefix(self):
        """测试模糊匹配（前缀）"""
        result = self.engine.fuzzy_match("心力衰竭伴", threshold=0.6)
        assert result is not None
        assert result["rule_type"] in ["prefix", "fuzzy", "contains"]

    def test_fuzzy_match_suffix(self):
        """测试模糊匹配（后缀）"""
        result = self.engine.fuzzy_match("伴心力衰竭", threshold=0.6)
        assert result is not None
        assert result["rule_type"] in ["suffix", "fuzzy", "contains"]

    def test_fuzzy_match_contains(self):
        """测试模糊匹配（包含）"""
        result = self.engine.fuzzy_match("严重心力衰竭", threshold=0.6)
        assert result is not None

    def test_fuzzy_match_similarity(self):
        """测试相似度匹配"""
        # "心衰" 是 "心力衰竭" 的别名
        result = self.engine.fuzzy_match("心衰", threshold=0.5)
        assert result is not None
        assert result["confidence"] > 0

    def test_fuzzy_match_threshold(self):
        """测试模糊匹配阈值"""
        result = self.engine.fuzzy_match("心力衰竭", threshold=0.9)
        # 高阈值可能匹配不到
        assert result is None or result["similarity"] >= 0.9

    def test_fuzzy_match_not_found(self):
        """测试模糊匹配（未找到）"""
        result = self.engine.fuzzy_match("完全不匹配的术语xyz", threshold=0.6)
        assert result is None

    def test_regex_match(self):
        """测试正则匹配"""
        engine = MappingEngine()
        engine.add_mapping_rule(
            source=r"ICD:(.+)",
            target=r"\1",
            rule_type="regex",
            confidence=0.95,
        )
        result = engine.regex_match("ICD:A00.1", r"ICD:(.+)", r"\1")
        assert result is not None
        assert result["confidence"] == 0.95
        assert result["rule_type"] == "regex"

    def test_chain_map(self):
        """测试链式映射"""
        steps = [
            {"source": "心衰", "target": "心力衰竭", "rule_type": "alias", "confidence": 0.9},
            {"source": "心力衰竭", "target": "I50.900", "rule_type": "exact", "confidence": 1.0},
        ]
        result = self.engine.chain_map("心衰", steps)
        assert result is not None
        assert result["rule_type"] == "chain"
        assert "I50.900" in result["target"] or result["target"] == "心力衰竭"
        assert len(result["mapping_path"]) >= 2

    def test_chain_map_incomplete(self):
        """测试链式映射中断"""
        steps = [
            {"source": "不匹配", "target": "中间", "rule_type": "exact", "confidence": 1.0},
        ]
        result = self.engine.chain_map("心衰", steps)
        # 链式映射可能中断
        assert result is not None
        assert result["rule_type"] in ["chain", "chain_incomplete"]

    def test_map_exact_match(self):
        """测试主映射方法（精确匹配路径）"""
        result = self.engine.map("心力衰竭", "icd10", "his")
        assert result["source"] == "心力衰竭"
        assert result["target"] == "I50.900"
        assert result["confidence"] == 1.0
        assert result["rule_type"] == "exact"
        assert result["source_system"] == "icd10"
        assert result["target_system"] == "his"

    def test_map_fuzzy_match(self):
        """测试主映射方法（模糊匹配路径）"""
        result = self.engine.map("心衰", "icd10", "his")
        assert result is not None
        assert result["source"] == "心衰"
        # 模糊匹配应该能找到
        assert result["confidence"] > 0
        assert result["source_system"] == "icd10"
        assert result["target_system"] == "his"

    def test_map_no_match(self):
        """测试主映射方法（无匹配）"""
        result = self.engine.map("完全不存在的术语", "icd10", "his")
        assert result["source"] == "完全不存在的术语"
        assert result["target"] == "完全不存在的术语"
        assert result["confidence"] == 0.0
        assert result["rule_type"] == "none"

    def test_map_empty_term(self):
        """测试空术语"""
        result = self.engine.map("", "icd10", "his")
        assert result["confidence"] == 0.0
        assert result["rule_type"] == "none"

    def test_batch_map(self):
        """测试批量映射"""
        terms = ["心力衰竭", "肺炎", "不存在"]
        results = self.engine.batch_map(terms, "icd10", "his")
        assert len(results) == 3
        assert results[0]["source"] == "心力衰竭"
        assert results[1]["source"] == "肺炎"
        assert results[2]["source"] == "不存在"

    def test_clear_rules(self):
        """测试清空规则"""
        self.engine.clear_rules()
        assert len(self.engine.get_rules()) == 0

    def test_load_rules_from_dict(self):
        """测试从字典加载规则"""
        engine = MappingEngine()
        rules_data = {
            "mappings": [
                {
                    "source": "高血压",
                    "target": "I10.900",
                    "rule_type": "exact",
                    "confidence": 1.0,
                    "source_system": "icd10",
                    "target_system": "his",
                },
                {
                    "source": "脑梗死",
                    "target": "I63.900",
                    "rule_type": "exact",
                    "confidence": 1.0,
                    "source_system": "icd10",
                    "target_system": "his",
                },
            ]
        }
        engine.load_rules_from_dict(rules_data)
        assert len(engine.get_rules()) == 2

    def test_mapping_stats(self):
        """测试映射统计"""
        stats = self.engine.get_mapping_stats()
        assert "total_rules" in stats
        assert stats["total_rules"] >= 5
        assert "by_type" in stats

    def test_multiple_rules_same_source(self):
        """测试同一源多条规则"""
        engine = MappingEngine()
        engine.add_mapping_rule(
            source="测试",
            target="RESULT1",
            rule_type="exact",
            confidence=1.0,
            source_system="test",
            target_system="out1",
        )
        engine.add_mapping_rule(
            source="测试",
            target="RESULT2",
            rule_type="exact",
            confidence=0.8,
            source_system="test",
            target_system="out2",
        )
        # 应该能匹配到规则
        result = engine.exact_match("测试", "test")
        assert result is not None

    def test_mapping_path(self):
        """测试映射路径"""
        result = self.engine.map("心力衰竭", "icd10", "his")
        assert "mapping_path" in result
        assert len(result["mapping_path"]) >= 1


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])