"""tests/test_normalizer.py - 输入标准化器单元测试"""

import pytest
import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from normalizer import InputNormalizer


class TestFullwidthToHalfwidth:
    """测试全角转半角"""

    def setup_method(self):
        self.normalizer = InputNormalizer()

    def test_english_fullwidth_to_halfwidth(self):
        """英文全角转半角"""
        assert self.normalizer.fullwidth_to_halfwidth('ＡＢＣ') == 'ABC'
        assert self.normalizer.fullwidth_to_halfwidth('ａｂｃ') == 'abc'
        assert self.normalizer.fullwidth_to_halfwidth('Ｈｅｌｌｏ') == 'Hello'

    def test_numbers_fullwidth_to_halfwidth(self):
        """数字全角转半角"""
        assert self.normalizer.fullwidth_to_halfwidth('１２３') == '123'
        assert self.normalizer.fullwidth_to_halfwidth('０１２３４５６７８９') == '0123456789'

    def test_mixed_fullwidth(self):
        """混合全角字符"""
        assert self.normalizer.fullwidth_to_halfwidth('Ａ１Ｂ２') == 'A1B2'
        assert self.normalizer.fullwidth_to_halfwidth('ＨＩ－１２３') == 'HI-123'

    def test_no_fullwidth(self):
        """无全角字符时保持不变"""
        assert self.normalizer.fullwidth_to_halfwidth('ABC123') == 'ABC123'
        assert self.normalizer.fullwidth_to_halfwidth('中文ABC') == '中文ABC'


class TestLowercaseEnglish:
    """测试大小写统一"""

    def setup_method(self):
        self.normalizer = InputNormalizer()

    def test_lowercase_english(self):
        """英文转小写"""
        assert self.normalizer.lowercase_english('ABC') == 'abc'
        assert self.normalizer.lowercase_english('Hello') == 'hello'
        assert self.normalizer.lowercase_english('PYTHON') == 'python'

    def test_mixed_case(self):
        """混合大小写"""
        assert self.normalizer.lowercase_english('HeLLo WoRLD') == 'hello world'

    def test_chinese_unchanged(self):
        """中文不受影响"""
        assert self.normalizer.lowercase_english('中文ABC') == '中文abc'
        assert self.normalizer.lowercase_english('心力衰竭') == '心力衰竭'


class TestRemoveSpecialChars:
    """测试特殊字符移除"""

    def setup_method(self):
        self.normalizer = InputNormalizer()

    def test_remove_punctuation(self):
        """移除标点符号"""
        assert self.normalizer.remove_special_chars('你好， 世界！') == '你好世界'
        assert self.normalizer.remove_special_chars('ICD:ABC') == 'ICDABC'
        assert self.normalizer.remove_special_chars('甲型-乙型') == '甲型乙型'

    def test_keep_chinese_english_numbers(self):
        """保留中文、英文、数字"""
        assert self.normalizer.remove_special_chars('测试123ABC') == '测试123ABC'
        assert self.normalizer.remove_special_chars('ICD10编码') == 'ICD10编码'

    def test_keep_parentheses(self):
        """保留括号"""
        assert self.normalizer.remove_special_chars('(ICD:ABC)') == '(ICDABC)'
        assert self.normalizer.remove_special_chars('（心电图）') == '(心电图)'

    def test_normalize_fullwidth_parentheses(self):
        """全角括号转半角"""
        assert self.normalizer.remove_special_chars('（检查结果）') == '(检查结果)'


class TestNormalizeSpaces:
    """测试空格标准化"""

    def setup_method(self):
        self.normalizer = InputNormalizer()

    def test_merge_multiple_spaces(self):
        """合并连续空格"""
        assert self.normalizer.normalize_spaces('你好   世界') == '你好 世界'
        assert self.normalizer.normalize_spaces('ICD   10') == 'ICD 10'

    def test_trim_spaces(self):
        """移除首尾空格"""
        assert self.normalizer.normalize_spaces('  你好  ') == '你好'
        assert self.normalizer.normalize_spaces('\t\n  中间  \n\t') == '中间'

    def test_keep_single_space(self):
        """保留单词间单空格"""
        assert self.normalizer.normalize_spaces('ICD 10 编码') == 'ICD 10 编码'


class TestChineseNumerals:
    """测试中文数字转换"""

    def setup_method(self):
        self.normalizer = InputNormalizer()

    def test_single_digit(self):
        """单个中文数字"""
        assert self.normalizer.normalize_chinese_numerals('一二三') == '123'
        assert self.normalizer.normalize_chinese_numerals('零') == '0'

    def test_double_digit(self):
        """两位数中文数字"""
        assert self.normalizer.normalize_chinese_numerals('十二') == '12'  # 十=10, 二=2
        assert self.normalizer.normalize_chinese_numerals('二十三') == '23'  # 二十=20, 三=3

    def test_hundred(self):
        """百位数"""
        assert self.normalizer.normalize_chinese_numerals('一百二十三') == '123'
        assert self.normalizer.normalize_chinese_numerals('三百四十五') == '345'

    def test_thousand(self):
        """千位数"""
        assert self.normalizer.normalize_chinese_numerals('一千二百三十四') == '1234'
        assert self.normalizer.normalize_chinese_numerals('五千') == '5000'

    def test_wan(self):
        """万"""
        assert self.normalizer.normalize_chinese_numerals('一万二千') == '12000'
        assert self.normalizer.normalize_chinese_numerals('三万四千五百六十七') == '34567'

    def test_yi(self):
        """亿"""
        assert self.normalizer.normalize_chinese_numerals('一亿二千万') == '120000000'
        assert self.normalizer.normalize_chinese_numerals('一亿') == '100000000'

    def test_ten_as_prefix(self):
        """十作为前缀"""
        assert self.normalizer.normalize_chinese_numerals('十三') == '13'  # 10+3
        assert self.normalizer.normalize_chinese_numerals('十五') == '15'

    def test_liang(self):
        """两代替二"""
        assert self.normalizer.normalize_chinese_numerals('两百') == '200'

    def test_chinese_numeral_in_text(self):
        """文本中的中文数字"""
        assert self.normalizer.normalize_chinese_numerals('住院三天') == '住院3天'
        assert self.normalizer.normalize_chinese_numerals('发热三十八度') == '发热38度'

    def test_no_chinese_numerals(self):
        """无中文数字时保持不变"""
        assert self.normalizer.normalize_chinese_numerals('ICD10编码') == 'ICD10编码'
        assert self.normalizer.normalize_chinese_numerals('心力衰竭') == '心力衰竭'


class TestHospitalAbbreviations:
    """测试医院缩写标准化"""

    def setup_method(self):
        self.normalizer = InputNormalizer()

    def test_cardiovascular_abbreviations(self):
        """心血管系统缩写"""
        assert self.normalizer.normalize_abbreviations('心衰') == '心力衰竭'
        assert self.normalizer.normalize_abbreviations('冠心病') == '冠状动脉粥样硬化性心脏病'
        assert self.normalizer.normalize_abbreviations('心梗') == '急性心肌梗死'
        assert self.normalizer.normalize_abbreviations('房颤') == '心房颤动'

    def test_respiratory_abbreviations(self):
        """呼吸系统缩写"""
        assert self.normalizer.normalize_abbreviations('慢支') == '慢性支气管炎'
        assert self.normalizer.normalize_abbreviations('支扩') == '支气管扩张'
        assert self.normalizer.normalize_abbreviations('COPD') == '慢性阻塞性肺疾病'

    def test_neurological_abbreviations(self):
        """神经系统缩写"""
        assert self.normalizer.normalize_abbreviations('脑梗') == '脑梗死'
        assert self.normalizer.normalize_abbreviations('脑出血') == '脑出血'
        assert self.normalizer.normalize_abbreviations('中风') == '脑卒中'
        assert self.normalizer.normalize_abbreviations('老年痴呆') == '阿尔茨海默病'

    def test_endocrine_abbreviations(self):
        """内分泌系统缩写"""
        assert self.normalizer.normalize_abbreviations('甲亢') == '甲状腺功能亢进症'
        assert self.normalizer.normalize_abbreviations('甲减') == '甲状腺功能减退症'

    def test_diagnostic_abbreviations(self):
        """检查/诊断缩写"""
        assert self.normalizer.normalize_abbreviations('CT') == '计算机断层扫描'
        assert self.normalizer.normalize_abbreviations('MRI') == '磁共振成像'
        assert self.normalizer.normalize_abbreviations('ECG') == '心电图'
        assert self.normalizer.normalize_abbreviations('B超') == 'B型超声检查'

    def test_no_match(self):
        """无匹配时保持不变"""
        assert self.normalizer.normalize_abbreviations('标准术语') == '标准术语'


class TestCustomAbbreviations:
    """测试自定义缩写"""

    def test_add_custom_abbreviation(self):
        """添加自定义缩写"""
        normalizer = InputNormalizer()
        normalizer.add_abbreviation('自定义缩写', '标准术语')
        assert normalizer.normalize_abbreviations('自定义缩写') == '标准术语'

    def test_custom_abbreviations_override(self):
        """自定义缩写可覆盖内置"""
        custom_map = {'心衰': '自定义心力衰竭'}
        normalizer = InputNormalizer(custom_abbreviations=custom_map)
        assert normalizer.normalize_abbreviations('心衰') == '自定义心力衰竭'


class TestFullNormalize:
    """测试完整标准化流程"""

    def setup_method(self):
        self.normalizer = InputNormalizer()

    def test_full_pipeline(self):
        """完整标准化流程"""
        # 全角转半角 + 大小写 + 缩写 + 空格
        result = self.normalizer.normalize('心衰 ＡＢＣ')
        assert result == '心力衰竭 abc'  # 空格保留

    def test_mixed_input(self):
        """混合输入"""
        result = self.normalizer.normalize('COPD（慢性阻塞性肺疾病）CT检查')
        # 括号标准化，缩写转换
        assert 'COPD' in result or '慢性阻塞性肺疾病' in result

    def test_empty_string(self):
        """空字符串"""
        assert self.normalizer.normalize('') == ''
        assert self.normalizer.normalize(None) == ''  # type: ignore

    def test_preserved_meaning(self):
        """保持语义"""
        result = self.normalizer.normalize('心力衰竭')
        assert result == '心力衰竭'


class TestGetAbbreviationMap:
    """测试获取缩写映射表"""

    def test_get_map(self):
        """获取映射表"""
        normalizer = InputNormalizer()
        abbr_map = normalizer.get_abbreviation_map()
        assert isinstance(abbr_map, dict)
        assert '心衰' in abbr_map
        assert abbr_map['心衰'] == '心力衰竭'

    def test_map_is_copy(self):
        """返回的是副本，修改不影响原对象"""
        normalizer = InputNormalizer()
        abbr_map = normalizer.get_abbreviation_map()
        abbr_map['不存在'] = '测试'
        assert '不存在' not in normalizer.get_abbreviation_map()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
