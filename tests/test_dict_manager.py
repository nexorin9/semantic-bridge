"""TerminologyDictManager 单元测试"""

import tempfile
from pathlib import Path

import pytest
import yaml

from src.dict_manager import TerminologyDictManager


class TestTerminologyDictManager:
    """术语字典管理器测试"""

    @pytest.fixture
    def temp_dict_dir(self):
        """创建临时字典目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def sample_yaml_content(self):
        """示例 YAML 内容"""
        return {
            "entries": [
                {
                    "code": "A00.1",
                    "name": "霍乱",
                    "aliases": ["古典霍乱", "O1群霍乱"],
                    "category": "传染病",
                    "standard_system": "ICD-10",
                },
                {
                    "code": "B20.9",
                    "name": "HIV 感染，未明",
                    "aliases": ["HIV", "艾滋病病毒"],
                    "category": "病毒性感染",
                    "standard_system": "ICD-10",
                },
                {
                    "code": "I50.0",
                    "name": "心力衰竭",
                    "aliases": ["心衰", "心功能不全"],
                    "category": "心血管疾病",
                    "standard_system": "ICD-10",
                },
            ]
        }

    @pytest.fixture
    def dict_manager_with_data(self, temp_dict_dir, sample_yaml_content):
        """创建带数据的字典管理器"""
        # 写入示例 YAML 文件
        yaml_path = temp_dict_dir / "icd10_sample.yaml"
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(sample_yaml_content, f, allow_unicode=True)

        dm = TerminologyDictManager()
        dm.load_from_directory(str(temp_dict_dir))
        return dm

    def test_load_from_directory(self, temp_dict_dir, sample_yaml_content):
        """测试从目录加载 YAML 字典"""
        yaml_path = temp_dict_dir / "icd10_sample.yaml"
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(sample_yaml_content, f, allow_unicode=True)

        dm = TerminologyDictManager()
        dm.load_from_directory(str(temp_dict_dir))

        systems = dm.list_systems()
        assert "icd10_sample" in systems
        assert dm.get_entry_count("icd10_sample") == 3

    def test_load_nonexistent_directory(self):
        """测试加载不存在的目录"""
        dm = TerminologyDictManager()
        dm.load_from_directory("/nonexistent/path")
        assert dm.list_systems() == []

    def test_list_systems(self, dict_manager_with_data):
        """测试列出系统"""
        systems = dict_manager_with_data.list_systems()
        assert "icd10_sample" in systems

    def test_search_by_name(self, dict_manager_with_data):
        """测试按名称搜索"""
        results = dict_manager_with_data.search("霍乱")
        assert len(results) == 1
        assert results[0]["code"] == "A00.1"
        assert results[0]["name"] == "霍乱"

    def test_search_by_alias(self, dict_manager_with_data):
        """测试按别名搜索"""
        results = dict_manager_with_data.search("心衰")
        assert len(results) == 1
        assert results[0]["code"] == "I50.0"
        assert "心衰" in results[0]["aliases"]

    def test_search_by_code(self, dict_manager_with_data):
        """测试按编码搜索"""
        results = dict_manager_with_data.search("B20.9")
        assert len(results) == 1
        assert results[0]["name"] == "HIV 感染，未明"

    def test_search_case_insensitive(self, dict_manager_with_data):
        """测试搜索大小写不敏感"""
        results = dict_manager_with_data.search("HIV")
        assert len(results) == 1

    def test_search_no_match(self, dict_manager_with_data):
        """测试无匹配结果"""
        results = dict_manager_with_data.search("不存在的术语")
        assert len(results) == 0

    def test_search_specific_system(self, dict_manager_with_data):
        """测试限定系统搜索"""
        results = dict_manager_with_data.search("霍乱", system="icd10_sample")
        assert len(results) == 1

        results = dict_manager_with_data.search("霍乱", system="nonexistent")
        assert len(results) == 0

    def test_add_entry_new(self, dict_manager_with_data):
        """测试添加新条目"""
        dict_manager_with_data.add_entry("icd10_sample", "J18.9", "肺炎", ["肺部感染"])

        entries = dict_manager_with_data.get_entries("icd10_sample")
        assert len(entries) == 4
        codes = [e["code"] for e in entries]
        assert "J18.9" in codes

    def test_add_entry_update_existing(self, dict_manager_with_data):
        """测试更新已存在条目"""
        dict_manager_with_data.add_entry("icd10_sample", "A00.1", "霍乱（更新）", ["新版霍乱"])

        entries = dict_manager_with_data.get_entries("icd10_sample")
        assert len(entries) == 3  # 数量不变
        a001_entry = next(e for e in entries if e["code"] == "A00.1")
        assert a001_entry["name"] == "霍乱（更新）"

    def test_add_entry_new_system(self, dict_manager_with_data):
        """测试添加到新系统"""
        dict_manager_with_data.add_entry("lis_new", "LIS001", "血糖", ["GLU"])

        assert "lis_new" in dict_manager_with_data.list_systems()
        assert dict_manager_with_data.get_entry_count("lis_new") == 1

    def test_remove_entry_existing(self, dict_manager_with_data):
        """测试删除已存在条目"""
        result = dict_manager_with_data.remove_entry("icd10_sample", "A00.1")
        assert result is True
        assert dict_manager_with_data.get_entry_count("icd10_sample") == 2

    def test_remove_entry_nonexistent(self, dict_manager_with_data):
        """测试删除不存在的条目"""
        result = dict_manager_with_data.remove_entry("icd10_sample", "NOTEXIST")
        assert result is False

    def test_remove_entry_nonexistent_system(self, dict_manager_with_data):
        """测试删除不存在的系统"""
        result = dict_manager_with_data.remove_entry("nonexistent", "A00.1")
        assert result is False

    def test_export(self, dict_manager_with_data):
        """测试导出字典"""
        exported = dict_manager_with_data.export("icd10_sample")
        assert exported is not None
        assert exported["system"] == "icd10_sample"
        assert exported["count"] == 3
        assert len(exported["entries"]) == 3

    def test_export_nonexistent_system(self, dict_manager_with_data):
        """测试导出不存在的系统"""
        exported = dict_manager_with_data.export("nonexistent")
        assert exported is None

    def test_get_entries(self, dict_manager_with_data):
        """测试获取所有条目"""
        entries = dict_manager_with_data.get_entries("icd10_sample")
        assert len(entries) == 3
        assert entries[0]["code"] == "A00.1"

    def test_get_entry_count(self, dict_manager_with_data):
        """测试获取条目数量"""
        assert dict_manager_with_data.get_entry_count("icd10_sample") == 3
        assert dict_manager_with_data.get_entry_count() == 3

    def test_clear_specific_system(self, dict_manager_with_data):
        """测试清空指定系统"""
        dict_manager_with_data.clear("icd10_sample")
        assert dict_manager_with_data.get_entry_count("icd10_sample") == 0
        assert "icd10_sample" in dict_manager_with_data.list_systems()

    def test_clear_all(self, dict_manager_with_data):
        """测试清空所有字典"""
        dict_manager_with_data.clear()
        assert dict_manager_with_data.get_entry_count() == 0

    def test_search_empty_query(self, dict_manager_with_data):
        """测试空查询"""
        results = dict_manager_with_data.search("")
        assert len(results) == 0

    def test_search_with_spaces(self, dict_manager_with_data):
        """测试带空格的查询"""
        results = dict_manager_with_data.search("  HIV ")
        assert len(results) == 1


class TestDictManagerIntegration:
    """集成测试"""

    @pytest.fixture
    def multi_system_dir(self):
        """创建多系统字典目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # ICD-10 字典
            icd10_data = {
                "entries": [
                    {"code": "I50.0", "name": "心力衰竭", "aliases": ["心衰"], "category": "心血管"},
                ]
            }
            with open(tmppath / "icd10.yaml", "w", encoding="utf-8") as f:
                yaml.dump(icd10_data, f)

            # 医保字典
            lis_data = {
                "entries": [
                    {"code": "GLU", "name": "血糖", "aliases": ["葡萄糖"], "category": "生化"},
                ]
            }
            with open(tmppath / "lis.yaml", "w", encoding="utf-8") as f:
                yaml.dump(lis_data, f)

            yield tmppath

    def test_load_multiple_systems(self, multi_system_dir):
        """测试加载多个系统"""
        dm = TerminologyDictManager()
        dm.load_from_directory(str(multi_system_dir))

        systems = dm.list_systems()
        assert "icd10" in systems
        assert "lis" in systems
        assert dm.get_entry_count() == 2

    def test_cross_system_search(self, multi_system_dir):
        """测试跨系统搜索"""
        dm = TerminologyDictManager()
        dm.load_from_directory(str(multi_system_dir))

        results = dm.search("心衰")
        assert len(results) == 1
        assert results[0]["_matched_system"] == "icd10"

        results = dm.search("血糖")
        assert len(results) == 1
        assert results[0]["_matched_system"] == "lis"
