"""InputNormalizer - 输入标准化器

提供文本预处理的标准化功能：
- 全角转半角（Ａ→A）
- 大小写统一
- 特殊字符移除
- 空格标准化
- 中文数字转阿拉伯数字
- 常见医院缩写标准化映射
"""

import re
from typing import Optional


# 全角字符范围映射表
FULLWIDTH_OFFSET = 0xFEE0

# 中文数字到阿拉伯数字的映射
CHINESE_NUMERALS = {
    '零': '0', '一': '1', '二': '1', '两': '2', '三': '3', '四': '4',
    '五': '5', '六': '6', '七': '7', '八': '8', '九': '9', '十': '10',
    '百': '100', '千': '1000', '万': '10000', '亿': '100000000',
    '〇': '0', '壹': '1', '贰': '2', '叁': '3', '肆': '4',
    '伍': '5', '陆': '6', '柒': '7', '捌': '8', '玖': '9',
    '拾': '10', '佰': '100', '仟': '1000', '萬': '10000', '億': '100000000',
}

# 常见医院缩写标准化映射
HOSPITAL_ABBREVIATION_MAP: dict[str, str] = {
    # 心血管系统
    '心衰': '心力衰竭',
    '冠心病': '冠状动脉粥样硬化性心脏病',
    '心梗': '急性心肌梗死',
    '扩心病': '扩张型心肌病',
    '肥心病': '肥厚型心肌病',
    '房颤': '心房颤动',
    '室颤': '心室颤动',
    '室早': '室性早搏',
    '房早': '房性早搏',
    '心动过速': '窦性心动过速',
    '心律失常': '心律失常',
    '高血压': '高血压病',
    '高血脂': '高脂血症',
    '高血糖': '糖尿病',
    '心功能不全': '心力衰竭',

    # 呼吸系统
    '慢支': '慢性支气管炎',
    '肺气肿': '阻塞性肺气肿',
    '肺心病': '肺源性心脏病',
    '支扩': '支气管扩张',
    '哮喘': '支气管哮喘',
    'COPD': '慢性阻塞性肺疾病',
    'ILD': '间质性肺病',
    'ARDS': '急性呼吸窘迫综合征',

    # 消化系统
    '胃炎': '慢性胃炎',
    '肝炎': '病毒性肝炎',
    '肝硬化': '肝硬化',
    '胆囊炎': '胆囊炎',
    '胆结石': '胆石症',
    '阑尾炎': '急性阑尾炎',
    '消化道出血': '上消化道出血',

    # 神经系统
    '脑梗': '脑梗死',
    '脑出血': '脑出血',
    'TIA': '短暂性脑缺血发作',
    '癫痫': '癫痫',
    '帕金森': '帕金森病',
    '老年痴呆': '阿尔茨海默病',
    '老年痴呆症': '阿尔茨海默病',
    '中风': '脑卒中',

    # 内分泌系统
    '甲亢': '甲状腺功能亢进症',
    '甲减': '甲状腺功能减退症',
    '甲炎': '甲状腺炎',

    # 泌尿系统
    '肾炎': '肾小球肾炎',
    '肾衰': '肾功能衰竭',
    '尿毒症': '慢性肾功能衰竭',
    '肾病': '肾病综合征',

    # 血液系统
    '再障': '再生障碍性贫血',
    'ITP': '特发性血小板减少性紫癜',
    '白血病': '白血病',

    # 骨科
    '骨折': '骨折',
    '腰椎间盘突出': '腰椎间盘突出症',
    '颈椎病': '颈椎病',

    # 常见检查/操作
    'CT': '计算机断层扫描',
    'MRI': '磁共振成像',
    'X光': 'X线检查',
    'B超': 'B型超声检查',
    '彩超': '彩色多普勒超声',
    '心电图': '心电图',
    'ECG': '心电图',
    'EEG': '脑电图',
    '化验': '实验室检查',
    '血常规': '血细胞分析',
    '尿常规': '尿液分析',

    # 药物类别
    '抗生素': '抗菌药物',
    '抗菌素': '抗菌药物',
    '止疼药': '镇痛药',
    '止痛药': '镇痛药',

    # 护理级别
    '一级护理': '一级护理',
    '二级护理': '二级护理',
    '三级护理': '三级护理',
    '特级护理': '特级护理',

    # 诊断相关
    '待查': '待查',
    '原因不明': '原因不明',
    '可疑': '可疑',
    '复查': '复查',
    '随诊': '随访',
}


class InputNormalizer:
    """输入标准化器"""

    def __init__(self, custom_abbreviations: Optional[dict[str, str]] = None):
        """初始化标准化器

        Args:
            custom_abbreviations: 自定义缩写映射表，会与内置映射合并
        """
        self._abbreviation_map: dict[str, str] = HOSPITAL_ABBREVIATION_MAP.copy()
        if custom_abbreviations:
            self._abbreviation_map.update(custom_abbreviations)

    def normalize(self, text: str) -> str:
        """标准化输入文本（完整流程）

        Args:
            text: 原始文本

        Returns:
            标准化后的文本
        """
        if not text:
            return ""

        result = text
        result = self.fullwidth_to_halfwidth(result)
        result = self.lowercase_english(result)
        result = self.remove_special_chars(result)
        result = self.normalize_spaces(result)
        result = self.normalize_chinese_numerals(result)
        result = self.normalize_abbreviations(result)

        return result

    def fullwidth_to_halfwidth(self, text: str) -> str:
        """全角转半角（Ａ→A）

        Args:
            text: 包含全角字符的文本

        Returns:
            转换为半角后的文本
        """
        result = []
        for char in text:
            code = ord(char)
            # 全角字符范围：0xFF01-0xFF5E
            if 0xFF01 <= code <= 0xFF5E:
                result.append(chr(code - FULLWIDTH_OFFSET))
            else:
                result.append(char)
        return ''.join(result)

    def lowercase_english(self, text: str) -> str:
        """大小写统一（英文部分转小写）

        Args:
            text: 包含英文的文本

        Returns:
            英文部分转为小写后的文本
        """
        result = []
        for char in text:
            code = ord(char)
            # 大写英文字母：A-Z (0x41-0x5A)
            if 0x41 <= code <= 0x5A:
                result.append(chr(code + 32))  # 转小写
            else:
                result.append(char)
        return ''.join(result)

    def remove_special_chars(self, text: str) -> str:
        """特殊字符移除（保留中文、英文、数字、括号）

        Args:
            text: 原始文本

        Returns:
            移除特殊字符后的文本
        """
        # 先移除标点符号（中文标点、英文标点等，但保留全角括号让后面的替换处理）
        # 只包含明确的CJK标点范围，不包含全角括号
        cjk_punct_pattern = r'[，。！？；：""''【】《》、·—…]'
        result = re.sub(cjk_punct_pattern, '', text)

        # 再移除其他非标准字符（保留中文、英文、数字、半角括号、全角括号、空格）
        pattern = r'[^\u4e00-\u9fff\u3400-\u4dbfA-Za-z0-9()（） ]'
        result = re.sub(pattern, '', result)

        # 统一全角括号为半角
        result = result.replace('（', '(').replace('）', ')')

        # 移除纯中文词之间的空格，保留中英之间的空格
        # 匹配：CJK字符 + 空格 + CJK字符，替换为两个CJK字符紧贴
        result = re.sub(r'([\u4e00-\u9fff\u3400-\u4dbf])\s+([\u4e00-\u9fff\u3400-\u4dbf])', r'\1\2', result)

        return result

    def normalize_spaces(self, text: str) -> str:
        """空格标准化（连续空格合并、中英文空格处理）

        Args:
            text: 原始文本

        Returns:
            标准化空格后的文本
        """
        # 合并连续空格
        result = re.sub(r'\s+', ' ', text)
        # 移除首尾空格
        result = result.strip()
        return result

    def normalize_chinese_numerals(self, text: str) -> str:
        """中文数字转阿拉伯数字

        支持：
        - 一二三 → 123
        - 一百二十三 → 123
        - 一万二千三百四十五 → 12345
        - 十 → 10
        - 两 → 2

        Args:
            text: 包含中文数字的文本

        Returns:
            转换后的文本
        """
        # 修正：二 = 2 (不是1)
        DIGIT_MAP = {
            '零': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4,
            '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
            '〇': 0, '壹': 1, '贰': 2, '叁': 3, '肆': 4,
            '伍': 5, '陆': 6, '柒': 7, '捌': 8, '玖': 9,
        }

        def parse_chinese_number(cn: str) -> str:
            """将中文数字字符串转换为阿拉伯数字"""
            if not cn:
                return ""

            # 快速路径：单个数字字符
            if len(cn) == 1:
                if cn in DIGIT_MAP:
                    return str(DIGIT_MAP[cn])
                return cn

            n = len(cn)
            result = 0
            i = 0

            # 检查是否有前导独立单位（如"十三"中的"十"在位置0）
            leading_unit = 0  # 0表示无前导单位
            if n >= 2 and cn[0] in ('十', '拾', '百', '佰', '千', '仟', '万', '萬', '亿', '億') and cn[1] in DIGIT_MAP:
                if cn[0] in ('十', '拾'):
                    leading_unit = 10
                elif cn[0] in ('百', '佰'):
                    leading_unit = 100
                elif cn[0] in ('千', '仟'):
                    leading_unit = 1000
                elif cn[0] in ('万', '萬'):
                    leading_unit = 10000
                elif cn[0] in ('亿', '億'):
                    leading_unit = 100000000

            while i < n:
                char = cn[i]

                # 跳过非数字字符（如零和前导单位）
                if char not in DIGIT_MAP:
                    i += 1
                    continue

                digit_val = DIGIT_MAP[char]

                # 查找下一个单位字符
                next_unit_pos = -1
                for j in range(i + 1, n):
                    if cn[j] in ('十', '拾', '百', '佰', '千', '仟', '万', '萬', '亿', '億'):
                        next_unit_pos = j
                        break

                if next_unit_pos >= 0:
                    unit = cn[next_unit_pos]

                    # 检查是否有组合单位（如百万 = 100*10000, 千万 = 10*1000*10000）
                    compound_multiplier = 1
                    check_pos = next_unit_pos + 1
                    while check_pos < n:
                        if cn[check_pos] in ('万', '億', '亿', '萬'):
                            if cn[check_pos] in ('万', '萬'):
                                compound_multiplier *= 10000
                            elif cn[check_pos] in ('亿', '億'):
                                compound_multiplier *= 100000000
                            check_pos += 1
                        else:
                            break

                    if unit in ('十', '拾'):
                        result += digit_val * 10 * compound_multiplier
                    elif unit in ('百', '佰'):
                        result += digit_val * 100 * compound_multiplier
                    elif unit in ('千', '仟'):
                        result += digit_val * 1000 * compound_multiplier
                    elif unit in ('万', '萬'):
                        result += digit_val * 10000
                    elif unit in ('亿', '億'):
                        result += digit_val * 100000000
                    i = check_pos
                else:
                    # 没有单位了 - 计算位置
                    remaining_digits = 0
                    for j in range(i, n):
                        if cn[j] in DIGIT_MAP:
                            remaining_digits += 1

                    if remaining_digits == 1:
                        # 最后一个数字：加上前导独立单位（如果有）
                        result += leading_unit
                        result += digit_val
                    else:
                        result += digit_val * (10 ** (remaining_digits - 1))
                    i += 1

            return str(result) if result > 0 else cn

        # 匹配中文数字序列（包含简体和繁体）
        pattern = r'[零一二三四五六七八九〇壹贰叁肆伍陆柒捌玖两百千万亿十拾佰仟萬億]+'

        def replace_chinese_number(match):
            cn = match.group()
            if cn in HOSPITAL_ABBREVIATION_MAP:
                return cn
            result = parse_chinese_number(cn)
            return result

        return re.sub(pattern, replace_chinese_number, text)

    def normalize_abbreviations(self, text: str) -> str:
        """常见医院缩写标准化映射（如「心衰」→「心力衰竭」）

        匹配时使用最长匹配优先原则，避免短缩写覆盖长缩写

        Args:
            text: 原始文本

        Returns:
            标准化后的文本
        """
        if not text:
            return ""

        # 按长度降序排列缩写（确保最长匹配优先）
        sorted_abbrevs = sorted(self._abbreviation_map.keys(), key=len, reverse=True)

        # 构造正则模式
        pattern = '|'.join(re.escape(abbr) for abbr in sorted_abbrevs)
        regex = re.compile(pattern)

        def replace(match):
            abbr = match.group()
            return self._abbreviation_map[abbr]

        return regex.sub(replace, text)

    def add_abbreviation(self, abbr: str, full: str) -> None:
        """添加自定义缩写映射

        Args:
            abbr: 缩写
            full: 标准术语
        """
        self._abbreviation_map[abbr] = full

    def get_abbreviation_map(self) -> dict[str, str]:
        """获取当前缩写映射表（只读副本）"""
        return self._abbreviation_map.copy()
