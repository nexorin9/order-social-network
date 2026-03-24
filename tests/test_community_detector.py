"""
单元测试：社区发现算法
测试 CommunityDetector 类的功能
"""

import pytest
import networkx as nx
from src.community_detector import CommunityDetector
from src.data_models import Drug, SocialCircle, CommunityStats


class TestCommunityDetector:
    """测试 CommunityDetector 类"""

    @pytest.fixture
    def karate_club_graph(self):
        """Zachary's Karate Club 图 - 经典社区发现测试网络"""
        G = nx.karate_club_graph()
        return G

    @pytest.fixture
    def simple_community_graph(self):
        """创建简单的社区测试图"""
        G = nx.Graph()
        # 社区1：节点 0, 1, 2, 3 (紧密连接)
        G.add_edge(0, 1)
        G.add_edge(0, 2)
        G.add_edge(0, 3)
        G.add_edge(1, 2)
        G.add_edge(1, 3)
        G.add_edge(2, 3)
        # 社区2：节点 4, 5, 6, 7 (紧密连接)
        G.add_edge(4, 5)
        G.add_edge(4, 6)
        G.add_edge(4, 7)
        G.add_edge(5, 6)
        G.add_edge(5, 7)
        G.add_edge(6, 7)
        # 连接两个社区的桥接边
        G.add_edge(3, 4)
        return G

    @pytest.fixture
    def drug_info(self):
        """创建测试用药品信息"""
        return {
            "D001": Drug(drug_id="D001", name="阿司匹林", category="心脑血管", department="心内科"),
            "D002": Drug(drug_id="D002", name="氯吡格雷", category="心脑血管", department="心内科"),
            "D003": Drug(drug_id="D003", name="青霉素", category="抗生素", department="感染科"),
            "D004": Drug(drug_id="D004", name="左氧氟沙星", category="抗生素", department="呼吸科"),
            "D005": Drug(drug_id="D005", name="奥美拉唑", category="消化系统", department="消化内科"),
            "D006": Drug(drug_id="D006", name="甲硝唑", category="抗生素", department="口腔科"),
            "D007": Drug(drug_id="D007", name="二甲双胍", category="糖尿病", department="内分泌科"),
            "D008": Drug(drug_id="D008", name="格列齐特", category="糖尿病", department="内分泌科"),
        }

    @pytest.fixture
    def drug_network(self, drug_info):
        """创建测试用药品网络"""
        G = nx.Graph()
        for drug_id, drug in drug_info.items():
            G.add_node(drug_id, name=drug.name, category=drug.category, department=drug.department)
        # 心脑血管社区：D001, D002
        G.add_edge("D001", "D002", weight=50)
        # 抗生素社区：D003, D004, D006
        G.add_edge("D003", "D004", weight=30)
        G.add_edge("D003", "D006", weight=20)
        G.add_edge("D004", "D006", weight=15)
        # 糖尿病社区：D007, D008
        G.add_edge("D007", "D008", weight=40)
        # 消化系统单独
        G.add_edge("D005", "D004", weight=10)  # D005 连接抗生素社区
        return G

    def test_detect_communities_louvain_karate_club(self, karate_club_graph):
        """测试 Louvain 算法在 Karate Club 网络上的社区发现"""
        detector = CommunityDetector()
        detector.set_graph(karate_club_graph)
        communities = detector.detect_communities_louvain()

        # Karate Club 已知有 4 个社区
        assert len(communities) >= 2  # 至少能分出社区
        assert all(isinstance(c, set) for c in communities)

        # 每个节点都应该属于某个社区
        all_nodes = set()
        for community in communities:
            all_nodes.update(community)
        assert len(all_nodes) == karate_club_graph.number_of_nodes()

    def test_detect_communities_louvain_simple_graph(self, simple_community_graph):
        """测试 Louvain 算法在简单图上的社区发现"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        communities = detector.detect_communities_louvain()

        # 应该有 2 个社区
        assert len(communities) == 2

        # 每个社区的大小应该约为 4
        sizes = [len(c) for c in communities]
        assert sorted(sizes) == [4, 4]

        # 节点 0,1,2,3 应该在同一个社区
        # 节点 4,5,6,7 应该在另一个社区
        community_0 = next(c for c in communities if 0 in c)
        community_1 = next(c for c in communities if 4 in c)

        assert {0, 1, 2, 3}.issubset(community_0)
        assert {4, 5, 6, 7}.issubset(community_1)

    def test_detect_communities_louvain_without_graph(self):
        """测试未设置图时抛出异常"""
        detector = CommunityDetector()
        with pytest.raises(ValueError, match="Graph not set"):
            detector.detect_communities_louvain()

    def test_get_community_stats_basic(self, simple_community_graph):
        """测试获取社区统计量"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        communities = detector.detect_communities_louvain()

        stats = detector.get_community_stats(communities[0])
        assert isinstance(stats, CommunityStats)
        assert stats.size == len(communities[0])
        assert stats.internal_edges >= 0
        assert 0 <= stats.internal_density <= 1
        assert 0 <= stats.avg_degree_centrality <= 1

    def test_get_community_stats_none_community(self, simple_community_graph):
        """测试未指定社区时返回第一个社区的统计量"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        communities = detector.detect_communities_louvain()

        stats = detector.get_community_stats()
        assert stats is not None
        assert isinstance(stats, CommunityStats)

    def test_get_community_stats_no_communities(self):
        """测试未检测社区时抛出异常"""
        detector = CommunityDetector()
        with pytest.raises(ValueError, match="Communities not detected"):
            detector.get_community_stats()

    def test_get_all_community_stats(self, simple_community_graph):
        """测试获取所有社区的统计量"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        detector.detect_communities_louvain()

        all_stats = detector.get_all_community_stats()
        assert len(all_stats) == 2
        assert all(isinstance(stats, CommunityStats) for stats in all_stats)

    def test_get_inter_community_edges(self, simple_community_graph):
        """测试获取跨社区边"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        detector.detect_communities_louvain()

        inter_edges = detector.get_inter_community_edges()

        # 应该只有一条跨社区边：3-4
        assert len(inter_edges) == 1
        u, v, data = inter_edges[0]
        assert {u, v} == {3, 4}

    def test_get_inter_community_summary(self, simple_community_graph):
        """测试获取跨社区连接汇总"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        detector.detect_communities_louvain()

        summary = detector.get_inter_community_summary()

        assert "total_inter_community_edges" in summary
        assert "num_communities" in summary
        assert summary["total_inter_community_edges"] == 1
        assert summary["num_communities"] == 2

    def test_label_communities(self, drug_info, drug_network):
        """测试为社区生成语义标签"""
        detector = CommunityDetector()
        detector.set_graph(drug_network)
        detector.set_drug_info(drug_info)
        detector.detect_communities_louvain()

        circles = detector.label_communities()

        assert len(circles) > 0
        assert all(isinstance(circle, SocialCircle) for circle in circles)
        # 每个社区都应该有标签
        assert all(circle.label for circle in circles)
        # 风险评分应该在 0-100 之间
        assert all(0 <= circle.risk_score <= 100 for circle in circles)

    def test_label_communities_without_drug_info(self, simple_community_graph):
        """测试未设置药品信息时仍能生成标签"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        detector.detect_communities_louvain()

        # 未设置 drug_info 时，drugs 列表为空，label 应该基于科室
        circles = detector.label_communities()
        assert len(circles) > 0

    def test_get_communities(self, simple_community_graph):
        """测试获取检测到的社区列表"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        communities = detector.detect_communities_louvain()

        stored_communities = detector.get_communities()
        assert stored_communities == communities

    def test_get_community_for_drug(self, simple_community_graph):
        """测试获取指定药品所属的社区ID"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        communities = detector.detect_communities_louvain()

        # 节点 0 应该在社区0中
        community_id = detector.get_community_for_drug(0)
        assert community_id == 0

        # 节点 4 应该在社区1中
        community_id = detector.get_community_for_drug(4)
        assert community_id == 1

    def test_get_community_for_nonexistent_drug(self, simple_community_graph):
        """测试获取不存在药品的社区ID返回None"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        detector.detect_communities_louvain()

        community_id = detector.get_community_for_drug(999)
        assert community_id is None

    def test_get_drugs_in_community(self, simple_community_graph):
        """测试获取指定社区内的所有药品ID"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        detector.detect_communities_louvain()

        drugs_in_0 = detector.get_drugs_in_community(0)
        drugs_in_1 = detector.get_drugs_in_community(1)

        assert len(drugs_in_0) == 4
        assert len(drugs_in_1) == 4
        assert set(drugs_in_0) == {0, 1, 2, 3}
        assert set(drugs_in_1) == {4, 5, 6, 7}

    def test_get_drugs_in_invalid_community(self, simple_community_graph):
        """测试获取无效社区ID返回空列表"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        detector.detect_communities_louvain()

        # 负数索引
        assert detector.get_drugs_in_community(-1) == []
        # 超出范围的索引
        assert detector.get_drugs_in_community(999) == []

    def test_community_detector_drug_network(self, drug_info, drug_network):
        """测试药品网络的社区发现"""
        detector = CommunityDetector()
        detector.set_graph(drug_network)
        detector.set_drug_info(drug_info)
        communities = detector.detect_communities_louvain()

        # 抗生素 D003, D004, D006 应该在一起
        antibiotics_community = None
        for community in communities:
            if "D003" in community:
                antibiotics_community = community
                break

        assert antibiotics_community is not None
        assert "D004" in antibiotics_community
        assert "D006" in antibiotics_community

    def test_community_risk_score_calculation(self, drug_info, drug_network):
        """测试社区风险评分计算"""
        detector = CommunityDetector()
        detector.set_graph(drug_network)
        detector.set_drug_info(drug_info)
        detector.detect_communities_louvain()
        circles = detector.label_communities()

        # 检查风险评分是否在有效范围内
        for circle in circles:
            assert 0 <= circle.risk_score <= 100

    def test_communities_sorted_by_size(self, simple_community_graph):
        """测试社区按大小降序排列"""
        detector = CommunityDetector()
        detector.set_graph(simple_community_graph)
        communities = detector.detect_communities_louvain()

        # 社区应该按大小降序排列
        sizes = [len(c) for c in communities]
        assert sizes == sorted(sizes, reverse=True)

    def test_circles_sorted_by_risk(self, drug_info, drug_network):
        """测试社交圈按风险评分降序排列"""
        detector = CommunityDetector()
        detector.set_graph(drug_network)
        detector.set_drug_info(drug_info)
        detector.detect_communities_louvain()
        circles = detector.label_communities()

        # 社交圈应该按风险评分降序排列
        risk_scores = [c.risk_score for c in circles]
        assert risk_scores == sorted(risk_scores, reverse=True)