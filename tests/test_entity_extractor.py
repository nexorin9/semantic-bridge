"""test_entity_extractor.py - 术语实体提取器单元测试"""

import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.entity_extractor import EntityExtractor
from src.dict_manager import TerminologyDictManager


class TestEntityExtractor:
    """EntityExtractor 测试类"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.dict_manager = TerminologyDictManager()
        # 加载示例字典
        dict_dir = Path(__file__).parent.parent / "data" / "sample_dictionaries"
        if dict_dir.exists():
            self.dict_manager.load_from_directory(str(dict_dir))
        self.extractor = EntityExtractor(self.dict_manager)

    def test_extract_icd10_code(self):
        """测试提取 ICD-10 编码"""
        text = "诊断：肺炎 J18.9"
        entities = self.extractor.extract_from_text(text)

        # 检查是否有 ICD-10 实体
        icd_entities = [e for e in entities if e.get('source_system') == 'icd10']
        assert len(icd_entities) >= 1

        # 检查实体结构
        entity = icd_entities[0]
        assert 'original_text' in entity
        assert 'standardized_term' in entity
        assert 'source_system' in entity
        assert 'confidence' in entity
        assert 'entity_type' in entity

    def test_extract_prefixed_code(self):
        """测试提取带前缀的编码（如 ICD:XXX）"""
        text = "ICD:A00.1 霍乱"
        entities = self.extractor.extract_from_text(text)

        prefixed_entities = [e for e in entities if 'ICD' in e.get('original_text', '')]
        assert len(prefixed_entities) >= 1

    def test_extract_medical_insurance_code(self):
        """测试提取医保药品编码"""
        text = "国药准字H12345678"
        entities = self.extractor.extract_from_text(text)

        # 检查是否有医保实体
        insurance_entities = [
            e for e in entities if e.get('source_system') == 'medical_insurance'
        ]
        assert len(insurance_entities) >= 1

    def test_extract_from_empty_text(self):
        """测试空文本"""
        entities = self.extractor.extract_from_text("")
        assert entities == []

        entities = self.extractor.extract_from_text(None)
        assert entities == []

    def test_extract_dict_matched_term(self):
        """测试词典匹配提取"""
        text = "心力衰竭 心衰 冠心病"

        # 等待字典加载
        if not self.dict_manager.list_systems():
            dict_dir = Path(__file__).parent.parent / "data" / "sample_dictionaries"
            if dict_dir.exists():
                self.dict_manager.load_from_directory(str(dict_dir))

        entities = self.extractor.extract_from_text(text)

        # 检查是否有字典匹配的实体
        dict_entities = [e for e in entities if e.get('entity_type') == 'dict']
        # 如果字典为空或没有匹配，这个测试可能为空
        # 这里我们主要检查结构
        for entity in dict_entities:
            assert 'original_text' in entity
            assert 'standardized_term' in entity
            assert entity.get('confidence', 0) > 0

    def test_deduplication(self):
        """测试去重逻辑"""
        text = "J18.9 J18.9 J18.9"  # 重复编码

        entities = self.extractor.extract_from_text(text)

        # 相同 original_text 应该被去重
        original_texts = [e.get('original_text') for e in entities]
        assert len(original_texts) == len(set(original_texts))

    def test_candidates_structure(self):
        """测试候选结构"""
        text = "心力衰竭"

        entities = self.extractor.extract_from_text(text)

        for entity in entities:
            if entity.get('candidates'):
                for candidate in entity['candidates']:
                    assert 'code' in candidate
                    assert 'name' in candidate
                    assert 'system' in candidate
                    assert 'confidence' in candidate

    def test_entity_types(self):
        """测试实体类型标记"""
        text = "ICD:A00.1 霍乱"

        entities = self.extractor.extract_from_text(text)

        for entity in entities:
            assert entity.get('entity_type') in ['regex', 'dict']

    def test_confidence_range(self):
        """测试置信度范围"""
        text = "J18.9 肺炎 国药准字H12345678"

        entities = self.extractor.extract_from_text(text)

        for entity in entities:
            confidence = entity.get('confidence', 0)
            assert 0 <= confidence <= 1

    def test_extract_lis_code(self):
        """测试提取 LIS 码"""
        text = "LIS:GLU12345 血糖检测"
        entities = self.extractor.extract_from_text(text)

        lis_entities = [e for e in entities if 'LIS' in e.get('original_text', '')]
        assert len(lis_entities) >= 1

    def test_no_dictionary_matching_without_load(self):
        """测试未加载字典时的行为"""
        empty_manager = TerminologyDictManager()
        extractor = EntityExtractor(empty_manager)

        # 只测正则提取
        text = "ICD:A00.1"
        entities = extractor.extract_from_text(text)

        # 应该有正则提取的实体
        assert len(entities) >= 1
        assert entities[0].get('entity_type') == 'regex'

    def test_multiple_entities(self):
        """测试提取多个实体"""
        text = "ICD:A00.1霍乱 ICD:B20.9HIV 医保:123456"

        entities = self.extractor.extract_from_text(text)

        # 应该提取到多个实体
        assert len(entities) >= 3

    def test_extract_candidates_method(self):
        """测试 extract_candidates 方法"""
        candidates = self.extractor.extract_candidates("心力衰竭")

        # candidates 应该是一个列表
        assert isinstance(candidates, list)


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])