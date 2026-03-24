"""
单元测试：药品共现网络构建器
测试 DrugGraphBuilder 类的功能
"""

import pytest
import networkx as nx
from src.graph_builder import DrugGraphBuilder, _make_graphml_safe
from src.data_models import Drug, NetworkStats


class TestDrugGraphBuilder:
    """测试 DrugGraphBuilder 类"""

    @pytest.fixture
    def drug_info(self):
        """创建测试用药品信息"""
        return {
            "D001": Drug(drug_id="D001", name="阿司匹林", category="心脑血管", department="心内科"),
            "D002": Drug(drug_id="D002", name="氯吡格雷", category="心脑血管", department="心内科"),
            "D003": Drug(drug_id="D003", name="青霉素", category="抗生素", department="感染科"),
            "D004": Drug(drug_id="D004", name="左氧氟沙星", category="抗生素", department="呼吸科"),
            "D005": Drug(drug_id="D005", name="奥美拉唑", category="消化系统", department="消化内科"),
        }

    @pytest.fixture
    def cooccurrence_data(self):
        """创建测试用共现数据"""
        return {
            ("D001", "D002"): {"count": 50, "departments": {"心内科", "老年科"}},
            ("D003", "D004"): {"count": 30, "departments": {"感染科", "呼吸科"}},
            ("D004", "D005"): {"count": 20, "departments": {"呼吸科", "消化内科"}},
        }

    def test_build_drug_drug_network_basic(self, drug_info, cooccurrence_data):
        """测试构建基本药品共现网络"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data)

        assert G is not None
        assert isinstance(G, nx.Graph)
        assert G.number_of_nodes() == 5  # 所有药品都作为节点
        assert G.number_of_edges() == 3  # 3条共现边

    def test_build_drug_drug_network_with_min_weight(self, drug_info, cooccurrence_data):
        """测试最小权重过滤"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)

        # 过滤掉权重小于40的边（D003-D004=30, D004-D005=20 会被过滤）
        G = builder.build_drug_drug_network(cooccurrence_data, min_weight=40)
        assert G.number_of_edges() == 1  # 只有 D001-D002 满足条件
        assert G.has_edge("D001", "D002")

    def test_build_drug_drug_network_no_filter(self, drug_info, cooccurrence_data):
        """测试不设置最小权重（默认值为1）"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data, min_weight=1)
        assert G.number_of_edges() == 3

    def test_build_drug_drug_network_edge_attributes(self, drug_info, cooccurrence_data):
        """测试边的属性是否正确设置"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data)

        # 检查 D001-D002 边的属性
        assert G["D001"]["D002"]["weight"] == 50
        assert G["D001"]["D002"]["n_departments"] == 2
        assert "心内科" in G["D001"]["D002"]["departments"]

    def test_build_drug_drug_network_node_attributes(self, drug_info, cooccurrence_data):
        """测试节点属性是否正确设置"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data)

        # 检查 D001 节点属性
        assert G.nodes["D001"]["name"] == "阿司匹林"
        assert G.nodes["D001"]["category"] == "心脑血管"
        assert G.nodes["D001"]["department"] == "心内科"

    def test_get_network_stats_basic(self, drug_info, cooccurrence_data):
        """测试网络统计量计算"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data)
        stats = builder.get_network_stats(G)

        assert isinstance(stats, NetworkStats)
        assert stats.node_count == 5
        assert stats.edge_count == 3
        assert stats.density > 0
        assert stats.avg_degree > 0
        assert stats.total_cooccurrences == 100  # 50 + 30 + 20

    def test_get_network_stats_empty_graph(self):
        """测试空图的统计量"""
        builder = DrugGraphBuilder()
        G = nx.Graph()
        stats = builder.get_network_stats(G)

        assert stats.node_count == 0
        assert stats.edge_count == 0
        assert stats.density == 0.0
        assert stats.avg_degree == 0.0
        assert stats.total_cooccurrences == 0

    def test_get_network_stats_no_network_set(self):
        """测试未设置网络时的默认行为"""
        builder = DrugGraphBuilder()
        stats = builder.get_network_stats()

        assert stats.node_count == 0
        assert stats.edge_count == 0

    def test_get_top_hub_drugs(self, drug_info, cooccurrence_data):
        """测试获取度数最高的药品"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data)

        top_hubs = builder.get_top_hub_drugs(n=2)
        assert len(top_hubs) <= 2
        # D004 连接了 D003 和 D005，度数为2
        # D001, D002, D003 各有1条边
        assert top_hubs[0][0] == "D004"
        assert top_hubs[0][1] == 2

    def test_get_degree_distribution(self, drug_info, cooccurrence_data):
        """测试度数分布"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data)

        degree_dist = builder.get_degree_distribution(G)
        assert len(degree_dist) == 5
        assert degree_dist["D004"] == 2
        assert degree_dist["D001"] == 1

    def test_build_drug_department_bipartite_graph(self, drug_info, cooccurrence_data):
        """测试构建药品-科室二部图"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        builder.set_cooccurrence_data(cooccurrence_data)

        department_usage = {
            "心内科": {"D001", "D002"},
            "感染科": {"D003"},
            "呼吸科": {"D004"},
            "消化内科": {"D005"},
        }

        B = builder.build_drug_department_bipartite_graph(cooccurrence_data, department_usage)

        assert B is not None
        assert isinstance(B, nx.Graph)
        # 验证二部图结构：节点包含药品节点（drug_id）和科室节点（department）
        assert B.number_of_nodes() == 9  # 5个药品 + 4个科室
        # 检查药品节点存在且有正确属性
        assert "D001" in B.nodes
        assert "D002" in B.nodes
        assert "D003" in B.nodes
        assert "D004" in B.nodes
        assert "D005" in B.nodes
        # 检查科室节点存在
        assert "心内科" in B.nodes
        assert "感染科" in B.nodes
        assert "呼吸科" in B.nodes
        assert "消化内科" in B.nodes

    def test_add_edge_weight(self, drug_info, cooccurrence_data):
        """测试添加边权重"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data)

        # 移除一条边的权重
        for u, v, data in list(G.edges(data=True)):
            if "weight" in data:
                del G[u][v]["weight"]

        G = builder.add_edge_weight(G, weight_attr="weight")

        # 验证所有边都有权重
        for u, v, data in G.edges(data=True):
            assert "weight" in data

    def test_save_and_load_graph(self, drug_info, cooccurrence_data, tmp_path):
        """测试保存和加载图"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data)

        # 保存为 GraphML
        graphml_path = tmp_path / "test_graph.graphml"
        builder.save_graph(G, str(graphml_path), format="graphml")
        assert graphml_path.exists()

        # 加载回来
        G_loaded = builder.load_graph(str(graphml_path), format="graphml")
        assert G_loaded.number_of_nodes() == G.number_of_nodes()
        assert G_loaded.number_of_edges() == G.number_of_edges()

    def test_get_drug_drug_network(self, drug_info, cooccurrence_data):
        """测试获取内部存储的药品共现网络"""
        builder = DrugGraphBuilder()
        builder.set_drug_info(drug_info)
        G = builder.build_drug_drug_network(cooccurrence_data)

        stored_G = builder.get_drug_drug_network()
        assert stored_G is G  # 应该是同一个对象

    def test_make_graphml_safe(self):
        """测试 GraphML 安全转换"""
        G = nx.Graph()
        G.add_node("A", name="Node A", categories=["cat1", "cat2"])
        G.add_node("B", name="Node B")
        G.add_edge("A", "B", weight=1, tags=["tag1", "tag2"])

        G_safe = _make_graphml_safe(G)

        # 验证 list 类型被转换为 JSON 字符串
        assert isinstance(G_safe.nodes["A"]["categories"], str)
        assert isinstance(G_safe.edges["A", "B"]["tags"], str)


class TestMakeGraphmlSafe:
    """测试 _make_graphml_safe 函数"""

    def test_handles_nested_lists(self):
        """测试处理嵌套列表"""
        G = nx.Graph()
        G.add_node("test", values=[[1, 2], [3, 4]])
        G_safe = _make_graphml_safe(G)
        assert G_safe.nodes["test"]["values"] == "[[1, 2], [3, 4]]"

    def test_handles_mixed_types(self):
        """测试处理混合类型"""
        G = nx.Graph()
        G.add_node("test", string="hello", number=42, float_num=3.14, boolean=True, none_val=None)
        G_safe = _make_graphml_safe(G)
        # 字符串、数字、浮点数、布尔值应该保持原样
        assert G_safe.nodes["test"]["string"] == "hello"
        assert G_safe.nodes["test"]["number"] == 42
        assert G_safe.nodes["test"]["float_num"] == 3.14
        assert G_safe.nodes["test"]["boolean"] == True
        # None 值应该被转换为字符串
        assert G_safe.nodes["test"]["none_val"] == "None"