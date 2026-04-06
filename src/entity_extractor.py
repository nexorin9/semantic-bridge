"""EntityExtractor - 术语实体提取器

从自由文本中提取关键术语实体，支持：
- 正则编码提取（ICD-10、医保药品编码）
- 词典匹配（基于 dict_manager 的术语）
- 实体消歧（同名多义时返回多候选）
"""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


class EntityExtractor:
    """术语实体提取器

    从自由文本（病历描述、医嘱备注）中提取关键术语实体，
    支持正则匹配（编码格式如「ICD:XXX」「医保:XXX」）和词典匹配，
    返回实体列表（含原文、标准化词、来源系统、置信度）。
    """

    # ICD-10 编码正则：字母 + 数字，最多 8 位（如 A00.1, B20.9, I21.001）
    ICD10_PATTERN = re.compile(
        r'\b([A-Z][0-9]{2}(?:\.[0-9]{1,4})?)\b'
    )

    # 医保药品编码正则：国药准字 + 字母 + 数字，或 H/C/S/Z + 数字
    MEDICAL_INSURANCE_DRUG_PATTERN = re.compile(
        r'\b(国药准字[A-Z][0-9]{8})\b|\b([BHCSZ][0-9]{9,10})\b'
    )

    # 检验码正则：通常为数字或字母数字组合（LIS 码）
    LIS_CODE_PATTERN = re.compile(
        r'\b(LIS[:：]?[A-Z0-9]{4,12})\b|\b([0-9]{6,10})\b'
    )

    # 带系统前缀的编码：如 ICD:A00.1、医保:123456
    PREFIXED_CODE_PATTERN = re.compile(
        r'\b(ICD[:：]\s*[A-Z0-9.]+)\b|\b(医保[:：]\s*[A-Z0-9]+)\b|\b(LIS[:：]\s*[A-Z0-9]+)\b'
    )

    def __init__(self, dict_manager):
        """初始化实体提取器

        Args:
            dict_manager: TerminologyDictManager 实例
        """
        self.dict_manager = dict_manager
        self._normalizer = None  # 延迟导入避免循环依赖

    @property
    def normalizer(self):
        """延迟加载 normalizer"""
        if self._normalizer is None:
            from src.normalizer import InputNormalizer
            self._normalizer = InputNormalizer()
        return self._normalizer

    def extract_from_text(self, text: str) -> list[dict[str, Any]]:
        """从文本中提取实体

        Args:
            text: 输入文本

        Returns:
            实体列表，每项包含：
            - original_text: 原文
            - standardized_term: 标准化术语
            - source_system: 来源系统
            - code: 编码（如果有）
            - confidence: 置信度
            - entity_type: 实体类型（regex/dict）
            - candidates: 多候选列表（用于消歧）
        """
        if not text:
            return []

        entities = []

        # Step 1: 正则编码提取
        regex_entities = self._extract_by_regex(text)
        entities.extend(regex_entities)

        # Step 2: 词典匹配
        dict_entities = self._extract_by_dictionary(text)
        entities.extend(dict_entities)

        # Step 3: 合并去重（保留高置信度）
        entities = self._deduplicate_entities(entities)

        return entities

    def _extract_by_regex(self, text: str) -> list[dict[str, Any]]:
        """通过正则表达式提取编码实体

        Args:
            text: 输入文本

        Returns:
            提取的实体列表
        """
        entities = []
        seen_codes = set()

        # 提取带前缀的编码（如 ICD:A00.1）
        for match in self.PREFIXED_CODE_PATTERN.finditer(text):
            matched = match.group()
            # 解析前缀和编码
            if matched.startswith('ICD') or matched.startswith('ICD'):
                code = re.sub(r'ICD[:：]\s*', '', matched)
                system = 'icd10'
                entity = self._create_regex_entity(
                    original_text=matched,
                    code=code,
                    system=system,
                    confidence=1.0
                )
                if code not in seen_codes:
                    entities.append(entity)
                    seen_codes.add(code)
            elif matched.startswith('医保') or matched.startswith('医保'):
                code = re.sub(r'医保[:：]\s*', '', matched)
                system = 'medical_insurance'
                entity = self._create_regex_entity(
                    original_text=matched,
                    code=code,
                    system=system,
                    confidence=1.0
                )
                if code not in seen_codes:
                    entities.append(entity)
                    seen_codes.add(code)
            elif matched.startswith('LIS') or matched.startswith('LIS'):
                code = re.sub(r'LIS[:：]\s*', '', matched)
                system = 'lis'
                entity = self._create_regex_entity(
                    original_text=matched,
                    code=code,
                    system=system,
                    confidence=1.0
                )
                if code not in seen_codes:
                    entities.append(entity)
                    seen_codes.add(code)

        # 提取 ICD-10 编码
        for match in self.ICD10_PATTERN.finditer(text):
            code = match.group()
            if code not in seen_codes:
                entity = self._create_regex_entity(
                    original_text=code,
                    code=code,
                    system='icd10',
                    confidence=0.95
                )
                entities.append(entity)
                seen_codes.add(code)

        # 提取医保药品编码
        for match in self.MEDICAL_INSURANCE_DRUG_PATTERN.finditer(text):
            matched = match.group()
            if matched not in seen_codes:
                entity = self._create_regex_entity(
                    original_text=matched,
                    code=matched,
                    system='medical_insurance',
                    confidence=0.9
                )
                entities.append(entity)
                seen_codes.add(matched)

        # 提取 LIS 码
        for match in self.LIS_CODE_PATTERN.finditer(text):
            matched = match.group()
            # 跳过纯数字（太通用）
            if matched.isdigit() and len(matched) < 8:
                continue
            if matched not in seen_codes and not matched.startswith('LIS:'):
                entity = self._create_regex_entity(
                    original_text=matched,
                    code=matched,
                    system='lis',
                    confidence=0.85
                )
                entities.append(entity)
                seen_codes.add(matched)

        return entities

    def _create_regex_entity(
        self,
        original_text: str,
        code: str,
        system: str,
        confidence: float
    ) -> dict[str, Any]:
        """创建正则提取的实体

        Args:
            original_text: 原始文本
            code: 编码
            system: 系统名称
            confidence: 置信度

        Returns:
            实体字典
        """
        # 尝试在字典中查找标准化术语
        standardized_term = code
        candidates = []

        search_results = self.dict_manager.search(code, system=system)
        if search_results:
            # 取第一个结果作为标准化术语
            standardized_term = search_results[0].get('name', code)
            # 保存所有候选用于消歧
            candidates = [
                {
                    'code': r.get('code', ''),
                    'name': r.get('name', ''),
                    'aliases': r.get('aliases', []),
                    'system': r.get('_matched_system', system),
                    'confidence': 0.95 if r.get('code') == code else 0.8
                }
                for r in search_results
            ]

        return {
            'original_text': original_text,
            'standardized_term': standardized_term,
            'source_system': system,
            'code': code,
            'confidence': confidence,
            'entity_type': 'regex',
            'candidates': candidates
        }

    def _extract_by_dictionary(self, text: str) -> list[dict[str, Any]]:
        """通过词典匹配提取实体

        基于输入标准化器进行缩写展开，然后匹配字典

        Args:
            text: 输入文本

        Returns:
            提取的实体列表
        """
        entities = []
        seen_terms = set()

        # 使用标准化器处理文本（展开缩写等）
        normalized_text = self.normalizer.normalize(text)

        # 搜索所有系统的字典
        for system in self.dict_manager.list_systems():
            entries = self.dict_manager.get_entries(system)
            for entry in entries:
                name = entry.get('name', '')
                aliases = entry.get('aliases', [])
                code = entry.get('code', '')

                # 检查标准名称是否在文本中
                if name and name in normalized_text:
                    if name not in seen_terms:
                        entity = self._create_dict_entity(
                            matched_text=name,
                            entry=entry,
                            system=system,
                            confidence=0.95
                        )
                        entities.append(entity)
                        seen_terms.add(name)

                # 检查别名是否在文本中
                for alias in aliases:
                    if alias and alias in normalized_text:
                        if alias not in seen_terms:
                            entity = self._create_dict_entity(
                                matched_text=alias,
                                entry=entry,
                                system=system,
                                confidence=0.9
                            )
                            entities.append(entity)
                            seen_terms.add(alias)

        return entities

    def _create_dict_entity(
        self,
        matched_text: str,
        entry: dict[str, Any],
        system: str,
        confidence: float
    ) -> dict[str, Any]:
        """创建词典匹配的实体

        Args:
            matched_text: 匹配到的文本
            entry: 字典条目
            system: 系统名称
            confidence: 置信度

        Returns:
            实体字典
        """
        code = entry.get('code', '')
        name = entry.get('name', '')

        # 获取所有同名候选（用于消歧）
        candidates = []
        search_results = self.dict_manager.search(name, system=system)
        if search_results:
            candidates = [
                {
                    'code': r.get('code', ''),
                    'name': r.get('name', ''),
                    'aliases': r.get('aliases', []),
                    'system': r.get('_matched_system', system),
                    'confidence': 0.95 if r.get('code') == code else 0.8
                }
                for r in search_results
            ]
        else:
            candidates = [
                {
                    'code': code,
                    'name': name,
                    'aliases': entry.get('aliases', []),
                    'system': system,
                    'confidence': confidence
                }
            ]

        return {
            'original_text': matched_text,
            'standardized_term': name,
            'source_system': system,
            'code': code,
            'confidence': confidence,
            'entity_type': 'dict',
            'candidates': candidates
        }

    def _deduplicate_entities(
        self, entities: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """合并去重实体，保留高置信度

        Args:
            entities: 实体列表

        Returns:
            去重后的实体列表
        """
        if not entities:
            return []

        # 按 original_text 分组
        grouped: dict[str, list[dict[str, Any]]] = {}
        for entity in entities:
            key = entity.get('original_text', '')
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(entity)

        # 每组保留最高置信度
        result = []
        for key, group in grouped.items():
            best = max(group, key=lambda e: e.get('confidence', 0))
            result.append(best)

        # 按出现位置排序
        def get_position(entity):
            text = entity.get('original_text', '')
            return 0  # 简化：保持原顺序

        return result

    def extract_candidates(self, term: str) -> list[dict[str, Any]]:
        """获取术语的所有可能候选（用于消歧）

        Args:
            term: 术语

        Returns:
            候选列表
        """
        results = self.dict_manager.search(term)
        candidates = []
        for r in results:
            candidates.append({
                'code': r.get('code', ''),
                'name': r.get('name', ''),
                'aliases': r.get('aliases', []),
                'system': r.get('_matched_system', ''),
                'confidence': 0.9
            })
        return candidates