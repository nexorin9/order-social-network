"""
单元测试：数据模型
测试 Drug、Order、CoOccurrence、SocialCircle、Anomaly 等模型的序列化
"""

import pytest
from datetime import datetime
from src.data_models import (
    Drug, Order, CoOccurrence, SocialCircle, Anomaly, NetworkStats, CommunityStats
)


class TestDrug:
    """测试 Drug 模型"""

    def test_drug_creation(self):
        """测试 Drug 对象创建"""
        drug = Drug(
            drug_id="D001",
            name="阿司匹林",
            category="心脑血管",
            department="心内科"
        )
        assert drug.drug_id == "D001"
        assert drug.name == "阿司匹林"
        assert drug.category == "心脑血管"
        assert drug.department == "心内科"

    def test_drug_to_dict(self):
        """测试 Drug 序列化"""
        drug = Drug(
            drug_id="D001",
            name="阿司匹林",
            category="心脑血管",
            department="心内科"
        )
        result = drug.to_dict()
        assert result["drug_id"] == "D001"
        assert result["name"] == "阿司匹林"
        assert result["category"] == "心脑血管"
        assert result["department"] == "心内科"


class TestOrder:
    """测试 Order 模型"""

    def test_order_creation(self):
        """测试 Order 对象创建"""
        timestamp = datetime(2024, 1, 1, 10, 30, 0)
        order = Order(
            order_id="O00001",
            patient_id="P001",
            department="心内科",
            drug_id="D001",
            timestamp=timestamp
        )
        assert order.order_id == "O00001"
        assert order.patient_id == "P001"
        assert order.department == "心内科"
        assert order.drug_id == "D001"
        assert order.timestamp == timestamp

    def test_order_to_dict(self):
        """测试 Order 序列化"""
        timestamp = datetime(2024, 1, 1, 10, 30, 0)
        order = Order(
            order_id="O00001",
            patient_id="P001",
            department="心内科",
            drug_id="D001",
            timestamp=timestamp
        )
        result = order.to_dict()
        assert result["order_id"] == "O00001"
        assert result["patient_id"] == "P001"
        assert result["department"] == "心内科"
        assert result["drug_id"] == "D001"
        assert result["timestamp"] == "2024-01-01T10:30:00"

    def test_order_to_dict_with_none_timestamp(self):
        """测试 Order 序列化（时间戳为 None）"""
        order = Order(
            order_id="O00001",
            patient_id="P001",
            department="心内科",
            drug_id="D001",
            timestamp=None
        )
        result = order.to_dict()
        assert result["timestamp"] is None


class TestCoOccurrence:
    """测试 CoOccurrence 模型"""

    def test_cooccurrence_creation(self):
        """测试 CoOccurrence 对象创建"""
        first_seen = datetime(2024, 1, 1, 0, 0, 0)
        last_seen = datetime(2024, 12, 31, 23, 59, 59)
        cooccurrence = CoOccurrence(
            drug_pair=("D001", "D002"),
            count=50,
            departments={"心内科", "神经外科"},
            first_seen=first_seen,
            last_seen=last_seen
        )
        assert cooccurrence.drug_pair == ("D001", "D002")
        assert cooccurrence.count == 50
        assert cooccurrence.departments == {"心内科", "神经外科"}

    def test_cooccurrence_to_dict(self):
        """测试 CoOccurrence 序列化"""
        first_seen = datetime(2024, 1, 1, 0, 0, 0)
        last_seen = datetime(2024, 12, 31, 23, 59, 59)
        cooccurrence = CoOccurrence(
            drug_pair=("D001", "D002"),
            count=50,
            departments={"心内科", "神经外科"},
            first_seen=first_seen,
            last_seen=last_seen
        )
        result = cooccurrence.to_dict()
        assert result["drug_pair"] == "D001-D002"
        assert result["count"] == 50
        assert set(result["departments"]) == {"心内科", "神经外科"}
        assert result["first_seen"] == "2024-01-01T00:00:00"
        assert result["last_seen"] == "2024-12-31T23:59:59"


class TestSocialCircle:
    """测试 SocialCircle 模型"""

    def test_social_circle_creation(self):
        """测试 SocialCircle 对象创建"""
        drugs = [
            Drug(drug_id="D001", name="阿司匹林", category="心脑血管", department="心内科"),
            Drug(drug_id="D002", name="氯吡格雷", category="心脑血管", department="心内科")
        ]
        circle = SocialCircle(
            circle_id="C001",
            drugs=drugs,
            department_cluster={"心内科"},
            risk_score=75.5,
            label="心内科用药圈"
        )
        assert circle.circle_id == "C001"
        assert len(circle.drugs) == 2
        assert circle.risk_score == 75.5
        assert circle.label == "心内科用药圈"

    def test_social_circle_to_dict(self):
        """测试 SocialCircle 序列化"""
        drugs = [
            Drug(drug_id="D001", name="阿司匹林", category="心脑血管", department="心内科")
        ]
        circle = SocialCircle(
            circle_id="C001",
            drugs=drugs,
            department_cluster={"心内科"},
            risk_score=75.5,
            label="心内科用药圈"
        )
        result = circle.to_dict()
        assert result["circle_id"] == "C001"
        assert len(result["drugs"]) == 1
        assert result["risk_score"] == 75.5
        assert result["label"] == "心内科用药圈"


class TestAnomaly:
    """测试 Anomaly 模型"""

    def test_anomaly_creation(self):
        """测试 Anomaly 对象创建"""
        anomaly = Anomaly(
            anomaly_id="A001",
            anomaly_type="high_degree",
            description="药品 D003 度数异常高",
            related_drugs=["D003"],
            risk_score=85.0,
            details={"degree": 50, "threshold": 10}
        )
        assert anomaly.anomaly_id == "A001"
        assert anomaly.anomaly_type == "high_degree"
        assert anomaly.risk_score == 85.0

    def test_anomaly_to_dict(self):
        """测试 Anomaly 序列化"""
        anomaly = Anomaly(
            anomaly_id="A001",
            anomaly_type="high_degree",
            description="药品 D003 度数异常高",
            related_drugs=["D003"],
            risk_score=85.0,
            details={"degree": 50, "threshold": 10}
        )
        result = anomaly.to_dict()
        assert result["anomaly_id"] == "A001"
        assert result["anomaly_type"] == "high_degree"
        assert result["risk_score"] == 85.0
        assert result["details"]["degree"] == 50


class TestNetworkStats:
    """测试 NetworkStats 模型"""

    def test_network_stats_to_dict(self):
        """测试 NetworkStats 序列化"""
        stats = NetworkStats(
            node_count=20,
            edge_count=100,
            density=0.5,
            avg_degree=10.0,
            total_cooccurrences=500
        )
        result = stats.to_dict()
        assert result["node_count"] == 20
        assert result["edge_count"] == 100
        assert result["density"] == 0.5
        assert result["avg_degree"] == 10.0
        assert result["total_cooccurrences"] == 500


class TestCommunityStats:
    """测试 CommunityStats 模型"""

    def test_community_stats_to_dict(self):
        """测试 CommunityStats 序列化"""
        stats = CommunityStats(
            community_id="C001",
            size=5,
            internal_edges=10,
            internal_density=0.8,
            avg_degree_centrality=0.6,
            main_categories=["心脑血管", "抗生素"]
        )
        result = stats.to_dict()
        assert result["community_id"] == "C001"
        assert result["size"] == 5
        assert result["internal_edges"] == 10
        assert result["internal_density"] == 0.8
        assert result["avg_degree_centrality"] == 0.6
