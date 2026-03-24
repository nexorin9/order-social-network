"""
单元测试：数据加载器
测试 load_orders_from_csv() 和 DataLoader 类的功能
"""

import pytest
import os
from datetime import datetime
from src.data_loader import load_orders_from_csv, DataLoader


# 使用实际存在的 mock_orders.csv 文件
MOCK_DATA_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "mock_orders.csv"
)


class TestLoadOrdersFromCsv:
    """测试 load_orders_from_csv 函数"""

    def test_load_orders_from_csv_basic(self):
        """测试基本 CSV 加载功能"""
        orders = load_orders_from_csv(MOCK_DATA_PATH)
        assert len(orders) > 0
        assert all(hasattr(o, "order_id") for o in orders)
        assert all(hasattr(o, "patient_id") for o in orders)
        assert all(hasattr(o, "department") for o in orders)
        assert all(hasattr(o, "drug_id") for o in orders)
        assert all(hasattr(o, "timestamp") for o in orders)

    def test_load_orders_fields_correctness(self):
        """测试加载的数据字段正确性"""
        orders = load_orders_from_csv(MOCK_DATA_PATH)
        first_order = orders[0]
        assert first_order.order_id.startswith("O")
        assert first_order.patient_id.startswith("P")
        assert first_order.department != ""
        assert first_order.drug_id.startswith("D")

    def test_load_orders_timestamp_parsing(self):
        """测试时间戳解析"""
        orders = load_orders_from_csv(MOCK_DATA_PATH)
        for order in orders:
            assert isinstance(order.timestamp, datetime)


class TestDataLoader:
    """测试 DataLoader 类"""

    def test_dataloader_from_csv(self):
        """测试从 CSV 创建 DataLoader"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        assert len(loader.orders) > 0
        assert len(loader.drug_ids) > 0
        assert len(loader.departments) > 0

    def test_dataloader_properties(self):
        """测试 DataLoader 属性"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        orders = loader.orders
        assert len(orders) > 0
        drug_ids = loader.drug_ids
        assert len(drug_ids) > 0
        departments = loader.departments
        assert len(departments) > 0

    def test_filter_by_department_single(self):
        """测试按单个科室过滤"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        # 获取第一个实际存在的科室
        first_dept = list(loader.departments)[0]
        filtered = loader.filter_by_department(first_dept)
        assert all(o.department == first_dept for o in filtered)

    def test_filter_by_department_nonexistent(self):
        """测试过滤不存在的科室返回空列表"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        filtered = loader.filter_by_department("不存在的科室")
        assert len(filtered) == 0

    def test_filter_by_departments_multiple(self):
        """测试按多个科室过滤"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        depts = list(loader.departments)[:2]  # 取前两个科室
        filtered = loader.filter_by_departments(depts)
        assert all(o.department in depts for o in filtered)

    def test_filter_by_drug(self):
        """测试按药品过滤"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        first_drug = list(loader.drug_ids)[0]
        filtered = loader.filter_by_drug(first_drug)
        assert all(o.drug_id == first_drug for o in filtered)

    def test_filter_by_date_range(self):
        """测试按日期范围过滤"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        start_date = datetime(2024, 1, 1, 0, 0, 0)
        end_date = datetime(2024, 12, 31, 23, 59, 59)
        filtered = loader.filter_by_date_range(start_date, end_date)
        for order in filtered:
            assert order.timestamp >= start_date
            assert order.timestamp <= end_date

    def test_filter_by_date_range_start_only(self):
        """测试仅指定开始日期"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        start_date = datetime(2024, 6, 1, 0, 0, 0)
        filtered = loader.filter_by_date_range(start_date=start_date)
        for order in filtered:
            assert order.timestamp >= start_date

    def test_filter_by_date_range_end_only(self):
        """测试仅指定结束日期"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        end_date = datetime(2024, 6, 30, 23, 59, 59)
        filtered = loader.filter_by_date_range(end_date=end_date)
        for order in filtered:
            assert order.timestamp <= end_date

    def test_get_drug_pairs(self):
        """测试获取药品对"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        pairs = loader.get_drug_pairs(same_patient=True, time_window_minutes=60)
        assert isinstance(pairs, list)
        # pairs 是 [(drug_id_1, drug_id_2, patient_id), ...]
        if len(pairs) > 0:
            assert len(pairs[0]) == 3

    def test_get_drug_usage_stats(self):
        """测试获取药品使用统计"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        stats = loader.get_drug_usage_stats()
        assert len(stats) > 0
        for drug_id, stat in stats.items():
            assert "count" in stat
            assert "departments" in stat
            assert "patients" in stat
            assert stat["count"] > 0

    def test_get_department_stats(self):
        """测试获取科室统计"""
        loader = DataLoader.from_csv(MOCK_DATA_PATH)
        stats = loader.get_department_stats()
        assert len(stats) > 0
        for dept, stat in stats.items():
            assert "order_count" in stat
            assert "drug_count" in stat
            assert "patient_count" in stat
            assert stat["order_count"] > 0
