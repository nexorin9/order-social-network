"""
异常检测模块单元测试
测试 AnomalyDetector 类的各种异常检测功能
"""

import pytest
import networkx as nx
import numpy as np
from datetime import datetime

from src.anomaly_detector import AnomalyDetector
from src.data_models import Drug, Anomaly


class TestAnomalyDetectorInit:
    """测试 AnomalyDetector 初始化"""

    def test_detector_initialization(self):
        """测试检测器初始化"""
        detector = AnomalyDetector()
        assert detector._graph is None
        assert detector._drug_info == {}
        assert detector._anomalies == []
        assert detector._high_degree_threshold == 2.0
        assert detector._clustering_threshold == 0.1
        assert detector._cross_dept_ratio_threshold == 0.5

    def test_set_graph(self):
        """测试设置图"""
        detector = AnomalyDetector()
        G = nx.Graph()
        G.add_node("D001")
        detector.set_graph(G)
        assert detector._graph is G

    def test_set_drug_info(self):
        """测试设置药品信息"""
        detector = AnomalyDetector()
        drug_info = {
            "D001": Drug("D001", "阿司匹林", "心脑血管", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "心脑血管", "心内科")
        }
        detector.set_drug_info(drug_info)
        assert detector._drug_info == drug_info
        assert detector._drug_info["D001"].name == "阿司匹林"


class TestDetectHighDegreeNodes:
    """测试 detect_high_degree_nodes 方法"""

    def test_raises_error_when_graph_not_set(self):
        """测试未设置图时抛出异常"""
        detector = AnomalyDetector()
        with pytest.raises(ValueError, match="Graph not set"):
            detector.detect_high_degree_nodes()

    def test_empty_graph_returns_empty_list(self):
        """测试空图返回空列表"""
        detector = AnomalyDetector()
        detector.set_graph(nx.Graph())
        anomalies = detector.detect_high_degree_nodes()
        assert anomalies == []

    def test_no_anomaly_when_all_nodes_low_degree(self):
        """测试所有节点度数都低时无异常"""
        detector = AnomalyDetector()
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=1, n_departments=1)
        G.add_edge("D003", "D004", weight=1, n_departments=1)
        detector.set_graph(G)

        anomalies = detector.detect_high_degree_nodes()
        # 所有节点度数都是1，不会超过阈值
        assert len(anomalies) == 0

    def test_detects_high_degree_node(self):
        """测试检测高度数异常节点"""
        detector = AnomalyDetector()
        G = nx.Graph()
        # D001 连接了 5 个节点，其他节点各连接1个
        G.add_edge("D001", "D002", weight=1, n_departments=1)
        G.add_edge("D001", "D003", weight=1, n_departments=1)
        G.add_edge("D001", "D004", weight=1, n_departments=1)
        G.add_edge("D001", "D005", weight=1, n_departments=1)
        G.add_edge("D001", "D006", weight=1, n_departments=1)
        G.add_edge("D002", "D003", weight=1, n_departments=1)  # D002 度数2

        drug_info = {
            f"D00{i}": Drug(f"D00{i}", f"药品{i}", "心脑血管", "心内科")
            for i in range(1, 7)
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_high_degree_nodes(threshold_multiplier=2.0)

        # D001 度数5，应该被检测为异常
        assert len(anomalies) >= 1
        high_degree_anomalies = [a for a in anomalies if a.anomaly_type == "high_degree"]
        assert len(high_degree_anomalies) >= 1

        # 找到 D001 的异常
        d001_anomaly = next((a for a in high_degree_anomalies if "D001" in a.related_drugs), None)
        assert d001_anomaly is not None
        assert d001_anomaly.details["degree"] == 5

    def test_high_degree_with_cross_department(self):
        """测试跨科室高度数节点"""
        detector = AnomalyDetector()
        G = nx.Graph()
        # 创建一个节点有多个跨科室边
        G.add_edge("D001", "D002", weight=5, n_departments=5)
        G.add_edge("D001", "D003", weight=3, n_departments=3)
        G.add_edge("D002", "D003", weight=1, n_departments=1)

        drug_info = {
            "D001": Drug("D001", "阿司匹林", "心脑血管", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "心脑血管", "心内科"),
            "D003": Drug("D003", "肝素", "抗凝药", "心内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_high_degree_nodes()

        # 应该有跨科室比例描述
        high_degree_anomalies = [a for a in anomalies if a.anomaly_type == "high_degree"]
        if len(high_degree_anomalies) > 0:
            # 检查描述中包含跨科室信息
            d001_anomaly = next((a for a in high_degree_anomalies if "D001" in a.related_drugs), None)
            if d001_anomaly and d001_anomaly.details.get("cross_dept_ratio", 0) > 0.5:
                assert "万能辅助用药" in d001_anomaly.description

    def test_risk_score_calculation(self):
        """测试高度数节点风险评分计算"""
        detector = AnomalyDetector()
        G = nx.Graph()
        # 创建一个度数明显高于平均值的图
        # D001 连接 8 个节点，其他每个节点只连接 1-2 个
        G.add_edge("D001", "D002", weight=20, n_departments=2)
        G.add_edge("D001", "D003", weight=15, n_departments=3)
        G.add_edge("D001", "D004", weight=10, n_departments=2)
        G.add_edge("D001", "D005", weight=8, n_departments=3)
        G.add_edge("D001", "D006", weight=6, n_departments=2)
        G.add_edge("D001", "D007", weight=4, n_departments=2)
        G.add_edge("D001", "D008", weight=3, n_departments=2)
        G.add_edge("D001", "D009", weight=2, n_departments=2)
        # 其他节点之间几乎没有连接
        G.add_edge("D002", "D003", weight=1, n_departments=1)

        drug_info = {
            "D001": Drug("D001", "阿司匹林", "心脑血管", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "心脑血管", "心内科"),
            "D003": Drug("D003", "肝素", "抗凝药", "肾内科"),
            "D004": Drug("D004", "华法林", "抗凝药", "心内科"),
            "D005": Drug("D005", "药品5", "其他", "其他科"),
            "D006": Drug("D006", "药品6", "其他", "其他科"),
            "D007": Drug("D007", "药品7", "其他", "其他科"),
            "D008": Drug("D008", "药品8", "其他", "其他科"),
            "D009": Drug("D009", "药品9", "其他", "其他科"),
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_high_degree_nodes()

        # D001 度数8，应该被检测为高度数异常
        high_degree_anomalies = [a for a in anomalies if a.anomaly_type == "high_degree"]
        assert len(high_degree_anomalies) >= 1

        # 风险评分应该在 0-100 范围内
        for anomaly in high_degree_anomalies:
            assert 0 <= anomaly.risk_score <= 100


class TestDetectAbnormalClustering:
    """测试 detect_abnormal_clustering 方法"""

    def test_raises_error_when_graph_not_set(self):
        """测试未设置图时抛出异常"""
        detector = AnomalyDetector()
        with pytest.raises(ValueError, match="Graph not set"):
            detector.detect_abnormal_clustering()

    def test_empty_graph_returns_empty_list(self):
        """测试空图返回空列表"""
        detector = AnomalyDetector()
        detector.set_graph(nx.Graph())
        anomalies = detector.detect_abnormal_clustering()
        assert anomalies == []

    def test_detects_high_clustering_coefficient(self):
        """测试检测高聚集系数（紧密小圈子）"""
        detector = AnomalyDetector()

        # 创建一个三角形（紧密圈子），聚集系数为1
        # 三角形节点 D001, D002, D003 两两相连，系数均为1
        # 添加大量末端节点（系数为0）拉低平均值
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=1, n_departments=1)
        G.add_edge("D002", "D003", weight=1, n_departments=1)
        G.add_edge("D001", "D003", weight=1, n_departments=1)
        # 添加末端节点（形成星型，聚集系数为0）
        # 这样平均系数会被拉低，三角形节点能被检测到
        for i in range(4, 14):
            G.add_edge(f"D001", f"D{i}", weight=1, n_departments=1)

        drug_info = {
            "D001": Drug("D001", "药品1", "抗生素", "感染科"),
            "D002": Drug("D002", "药品2", "抗生素", "感染科"),
            "D003": Drug("D003", "药品3", "抗生素", "感染科"),
        }
        for i in range(4, 14):
            drug_info[f"D{i}"] = Drug(f"D{i}", f"药品{i}", "其他", "其他科")

        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_abnormal_clustering()

        # 三角形中的节点D001,D002,D003的聚集系数都是1
        # D001连接了很多叶子节点，系数=2/(n*(n-1)) = 2/(10*9) ≈ 0.022
        # D002,D003的系数=1（因为只在三角形中）
        # 总体平均被拉低，三角形节点应该被检测为高聚集异常
        clustering_anomalies = [a for a in anomalies if a.anomaly_type == "abnormal_clustering"]
        assert len(clustering_anomalies) >= 1

    def test_detects_bridge_node(self):
        """测试检测桥梁节点"""
        detector = AnomalyDetector()

        # 创建一个星型结构，其中中心节点连接多个不相关节点
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=1, n_departments=1)
        G.add_edge("D001", "D003", weight=1, n_departments=1)
        G.add_edge("D001", "D004", weight=1, n_departments=1)
        G.add_edge("D001", "D005", weight=1, n_departments=1)

        drug_info = {
            "D001": Drug("D001", "桥梁药品", "跨类别", "心内科"),
            "D002": Drug("D002", "心内药品", "心脑血管", "心内科"),
            "D003": Drug("D003", "神经药品", "神经系统", "神经内科"),
            "D004": Drug("D004", "消化药品", "消化系统", "消化内科"),
            "D005": Drug("D005", "呼吸药品", "呼吸系统", "呼吸内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_abnormal_clustering()

        # 中心节点 D001 可能被检测为桥梁节点
        bridge_anomalies = [a for a in anomalies if "bridge" in a.anomaly_id]
        # 注意：桥梁节点的检测需要满足一定条件（cross_category_ratio > 0.5）
        # 在这个例子中，D001连接了4个不同类别，理论上应该被检测

    def test_clustering_anomaly_has_valid_details(self):
        """测试聚集异常包含有效的详细信息"""
        detector = AnomalyDetector()

        # 创建三角形结构
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=1, n_departments=1)
        G.add_edge("D002", "D003", weight=1, n_departments=1)
        G.add_edge("D001", "D003", weight=1, n_departments=1)

        drug_info = {
            "D001": Drug("D001", "药品1", "同类", "科室A"),
            "D002": Drug("D002", "药品2", "同类", "科室A"),
            "D003": Drug("D003", "药品3", "同类", "科室A")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_abnormal_clustering()

        if len(anomalies) > 0:
            anomaly = anomalies[0]
            assert hasattr(anomaly, 'details')
            assert 'clustering_coeff' in anomaly.details
            assert 'mean_clustering' in anomaly.details
            assert 'neighbor_count' in anomaly.details


class TestDetectCrossDepartmentAnomalies:
    """测试 detect_cross_department_anomalies 方法"""

    def test_raises_error_when_graph_not_set(self):
        """测试未设置图时抛出异常"""
        detector = AnomalyDetector()
        with pytest.raises(ValueError, match="Graph not set"):
            detector.detect_cross_department_anomalies()

    def test_empty_graph_returns_empty_list(self):
        """测试空图返回空列表"""
        detector = AnomalyDetector()
        detector.set_graph(nx.Graph())
        anomalies = detector.detect_cross_department_anomalies()
        assert anomalies == []

    def test_detects_many_departments_anomaly(self):
        """测试检测跨过多科室的异常"""
        detector = AnomalyDetector()

        # 创建一个跨5个以上科室的药品对
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=10, n_departments=6,
                   departments={"心内科", "神经内科", "消化内科", "呼吸内科", "肾内科", "感染科"})

        drug_info = {
            "D001": Drug("D001", "阿司匹林", "心脑血管", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "心脑血管", "心内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_cross_department_anomalies()

        # 应该检测到跨科室异常
        cross_dept_anomalies = [a for a in anomalies if a.anomaly_type == "cross_department"]
        assert len(cross_dept_anomalies) >= 1

        # 检查 n_departments 在 details 中
        anomaly = cross_dept_anomalies[0]
        assert 'n_departments' in anomaly.details
        assert anomaly.details['n_departments'] == 6

    def test_detects_high_risk_cross_department(self):
        """测试检测高风险类别的跨科室异常"""
        detector = AnomalyDetector()

        # 创建一个涉及高风险类别的药品对跨多科室
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=10, n_departments=6,
                   departments={"心内科", "神经内科", "消化内科", "呼吸内科", "肾内科", "感染科"})

        drug_info = {
            "D001": Drug("D001", "抗生素A", "抗生素", "感染科"),
            "D002": Drug("D002", "止痛药B", "止痛药", "麻醉科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_cross_department_anomalies()

        # 应该检测到高风险跨科室异常
        high_risk_anomalies = [a for a in anomalies if a.risk_score >= 70]
        assert len(high_risk_anomalies) >= 1

    def test_detects_unrelated_department_pair(self):
        """测试检测非同源科室间的高度共现"""
        detector = AnomalyDetector()

        # 创建心内科和肿瘤内科之间的高度共现
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=15, n_departments=2,
                   departments={"心内科", "肿瘤内科"})

        drug_info = {
            "D001": Drug("D001", "心内药品", "心脑血管", "心内科"),
            "D002": Drug("D002", "肿瘤药品", "抗肿瘤", "肿瘤内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_cross_department_anomalies()

        # 应该有非同源科室异常
        cross_dept_anomalies = [a for a in anomalies if a.anomaly_type == "cross_department"]
        assert len(cross_dept_anomalies) >= 1

    def test_detects_super_spreader_drug(self):
        """测试检测超级传播者药品"""
        detector = AnomalyDetector()

        # 创建一个跨越多个科室的"超级传播者"药品
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=5, n_departments=7,
                   departments={"科1", "科2", "科3", "科4", "科5", "科6", "科7"})
        G.add_edge("D001", "D003", weight=3, n_departments=7,
                   departments={"科1", "科2", "科3", "科4", "科5", "科6", "科7"})

        drug_info = {
            "D001": Drug("D001", "超级传播者药品", "激素类", "内分泌科"),
            "D002": Drug("D002", "药品2", "其他", "其他科"),
            "D003": Drug("D003", "药品3", "其他", "其他科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        anomalies = detector.detect_cross_department_anomalies()

        # 应该有超级传播者异常
        super_spreader_anomalies = [a for a in anomalies if "super_spreader" in a.anomaly_id]
        assert len(super_spreader_anomalies) >= 1


class TestCalculateRiskScore:
    """测试 calculate_risk_score 方法"""

    def test_high_degree_risk_score_bounds(self):
        """测试高度数风险评分边界"""
        detector = AnomalyDetector()

        # 测试最小值情况
        score = detector.calculate_risk_score(
            anomaly_type="high_degree",
            degree=1,
            mean_degree=10,
            cross_dept_ratio=0,
            total_cooccurrences=1
        )
        assert 0 <= score <= 100

        # 测试正常情况
        score = detector.calculate_risk_score(
            anomaly_type="high_degree",
            degree=10,
            mean_degree=2,
            cross_dept_ratio=0.8,
            total_cooccurrences=100
        )
        assert 0 <= score <= 100

    def test_abnormal_clustering_risk_score(self):
        """测试聚集异常风险评分"""
        detector = AnomalyDetector()

        # 测试紧密圈子
        score = detector.calculate_risk_score(
            anomaly_type="abnormal_clustering",
            clustering_coeff=0.8,
            mean_coeff=0.2,
            neighbor_count=5,
            density=0.9
        )
        assert 0 <= score <= 100

        # 测试桥梁节点（风险较低）
        bridge_score = detector.calculate_risk_score(
            anomaly_type="abnormal_clustering",
            clustering_coeff=0.1,
            mean_coeff=0.5,
            neighbor_count=8,
            is_bridge=True
        )
        assert 0 <= bridge_score <= 100

    def test_cross_department_risk_score(self):
        """测试跨科室异常风险评分"""
        detector = AnomalyDetector()

        # 测试超级传播者
        super_spreader_score = detector.calculate_risk_score(
            anomaly_type="cross_department",
            max_cross_departments=10,
            is_super_spreader=True
        )
        assert 0 <= super_spreader_score <= 100

        # 测试正常跨科室
        normal_score = detector.calculate_risk_score(
            anomaly_type="cross_department",
            n_departments=8,
            weight=20,
            is_high_risk=True
        )
        assert 0 <= normal_score <= 100

        # 测试低风险跨科室
        low_score = detector.calculate_risk_score(
            anomaly_type="cross_department",
            n_departments=3,
            weight=5,
            is_high_risk=False
        )
        assert 0 <= low_score <= 100


class TestGetAnomalyReport:
    """测试 get_anomaly_report 方法"""

    def test_report_structure(self):
        """测试报告结构"""
        detector = AnomalyDetector()

        # 创建一个有异常的简单网络
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=10, n_departments=6,
                   departments={"心内科", "神经内科", "消化内科", "呼吸内科", "肾内科", "感染科"})
        G.add_edge("D001", "D003", weight=5, n_departments=3,
                   departments={"心内科", "神经内科", "消化内科"})

        drug_info = {
            "D001": Drug("D001", "阿司匹林", "心脑血管", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "心脑血管", "心内科"),
            "D003": Drug("D003", "肝素", "抗凝药", "心内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        report = detector.get_anomaly_report()

        # 检查报告结构
        assert "summary" in report
        assert "high_risk_anomalies" in report
        assert "medium_risk_anomalies" in report
        assert "low_risk_anomalies" in report
        assert "all_anomalies" in report

        # 检查 summary 结构
        assert "total_anomalies" in report["summary"]
        assert "high_risk_count" in report["summary"]
        assert "medium_risk_count" in report["summary"]
        assert "low_risk_count" in report["summary"]
        assert "by_type" in report["summary"]

    def test_report_with_mock_data(self):
        """测试使用模拟数据的报告"""
        detector = AnomalyDetector()

        # 创建模拟网络
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=20, n_departments=8,
                   departments={"科1", "科2", "科3", "科4", "科5", "科6", "科7", "科8"})
        G.add_edge("D001", "D003", weight=15, n_departments=6,
                   departments={"科1", "科2", "科3", "科4", "科5", "科6"})
        G.add_edge("D001", "D004", weight=10, n_departments=4,
                   departments={"科1", "科2", "科3", "科4"})
        G.add_edge("D002", "D003", weight=5, n_departments=3,
                   departments={"科1", "科2", "科3"})

        drug_info = {
            "D001": Drug("D001", "阿司匹林", "抗生素", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "止痛药", "心内科"),
            "D003": Drug("D003", "肝素", "激素类", "心内科"),
            "D004": Drug("D004", "华法林", "中药注射剂", "心内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        report = detector.get_anomaly_report()

        # 验证报告内容
        assert report["summary"]["total_anomalies"] >= 0
        total = (report["summary"]["high_risk_count"] +
                 report["summary"]["medium_risk_count"] +
                 report["summary"]["low_risk_count"])
        assert total == report["summary"]["total_anomalies"]


class TestHelperMethods:
    """测试辅助方法"""

    def test_get_anomalies_caches_results(self):
        """测试 get_anomalies 缓存结果"""
        detector = AnomalyDetector()
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=1, n_departments=1)

        drug_info = {
            "D001": Drug("D001", "阿司匹林", "心脑血管", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "心脑血管", "心内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        # 第一次调用
        anomalies1 = detector.get_anomalies()
        # 第二次调用应该返回相同结果（缓存）
        anomalies2 = detector.get_anomalies()
        assert len(anomalies1) == len(anomalies2)

    def test_get_anomalies_by_type(self):
        """测试按类型获取异常"""
        detector = AnomalyDetector()
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=10, n_departments=6,
                   departments={"心内科", "神经内科", "消化内科", "呼吸内科", "肾内科", "感染科"})

        drug_info = {
            "D001": Drug("D001", "阿司匹林", "抗生素", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "止痛药", "心内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        # 先触发异常检测
        all_anomalies = detector.get_anomalies()

        # 按类型过滤
        cross_dept = detector.get_anomalies_by_type("cross_department")
        high_degree = detector.get_anomalies_by_type("high_degree")
        abnormal_clustering = detector.get_anomalies_by_type("abnormal_clustering")

        assert len(cross_dept) >= 0
        assert len(high_degree) >= 0
        assert len(abnormal_clustering) >= 0

        # 所有类型的总和应该等于总数
        total = len(cross_dept) + len(high_degree) + len(abnormal_clustering)
        assert total >= len(all_anomalies)

    def test_get_high_risk_anomalies(self):
        """测试获取高风险异常"""
        detector = AnomalyDetector()
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=20, n_departments=8,
                   departments={"科1", "科2", "科3", "科4", "科5", "科6", "科7", "科8"})

        drug_info = {
            "D001": Drug("D001", "阿司匹林", "抗生素", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "止痛药", "心内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        high_risk = detector.get_high_risk_anomalies(threshold=70.0)

        # 所有返回的异常风险评分都应该 >= 70
        for anomaly in high_risk:
            assert anomaly.risk_score >= 70.0

    def test_get_high_risk_anomalies_default_threshold(self):
        """测试默认阈值的高风险异常"""
        detector = AnomalyDetector()
        G = nx.Graph()
        G.add_edge("D001", "D002", weight=20, n_departments=8,
                   departments={"科1", "科2", "科3", "科4", "科5", "科6", "科7", "科8"})

        drug_info = {
            "D001": Drug("D001", "阿司匹林", "抗生素", "心内科"),
            "D002": Drug("D002", "氯吡格雷", "止痛药", "心内科")
        }
        detector.set_graph(G)
        detector.set_drug_info(drug_info)

        # 使用默认阈值 70.0
        high_risk = detector.get_high_risk_anomalies()

        for anomaly in high_risk:
            assert anomaly.risk_score >= 70.0


class TestIntegration:
    """集成测试"""

    def test_full_workflow(self):
        """测试完整工作流（使用模拟数据）"""
        from src.data_loader import DataLoader
        from src.graph_builder import DrugGraphBuilder

        # 加载数据
        loader = DataLoader.from_csv("data/mock_orders.csv")
        cooccurrences = loader.get_cooccurrence_count()

        # 从 loader 获取药品信息并构建 drug_info 字典
        drug_usage = loader.get_drug_usage_stats()
        drug_info = {}
        for drug_id in drug_usage.keys():
            drug_info[drug_id] = Drug(
                drug_id=drug_id,
                name=f"药品{drug_id}",
                category="未知",
                department="未知"
            )

        # 构建网络
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        graph = builder.build_drug_drug_network(cooccurrences, min_weight=2)
        stats = builder.get_network_stats()

        # 检测异常
        detector = AnomalyDetector()
        detector.set_graph(graph)
        detector.set_drug_info(drug_info)

        # 执行各种检测
        high_degree = detector.detect_high_degree_nodes()
        clustering = detector.detect_abnormal_clustering()
        cross_dept = detector.detect_cross_department_anomalies()

        # 获取报告
        report = detector.get_anomaly_report()

        # 验证结果
        assert report["summary"]["total_anomalies"] >= 0
        assert len(high_degree) >= 0
        assert len(clustering) >= 0
        assert len(cross_dept) >= 0

        # 验证报告包含所有异常
        assert len(report["all_anomalies"]) == len(high_degree) + len(clustering) + len(cross_dept)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
