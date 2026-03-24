"""
药品共现网络构建器
构建药品×药品共现网络和药品-科室二部图
"""

import json
import networkx as nx
from typing import Dict, List, Set, Tuple, Optional
from pathlib import Path

from .data_models import NetworkStats, Drug


def _make_graphml_safe(G: nx.Graph) -> nx.Graph:
    """
    将图转换为GraphML兼容格式（处理不支持的类型）

    Args:
        G: 原始图对象

    Returns:
        转换后的图对象
    """
    # 创建深拷贝避免修改原图
    H = G.copy()

    # 处理节点属性中的list类型
    for node in H.nodes():
        for key, value in H.nodes[node].items():
            if isinstance(value, list):
                H.nodes[node][key] = json.dumps(value)
            elif not isinstance(value, (str, int, float, bool)):
                H.nodes[node][key] = str(value)

    # 处理边属性中的list类型
    for u, v, data in H.edges(data=True):
        for key, value in data.items():
            if isinstance(value, list):
                H.edges[u, v][key] = json.dumps(value)
            elif not isinstance(value, (str, int, float, bool)):
                H.edges[u, v][key] = str(value)

    return H


class DrugGraphBuilder:
    """药品共现网络构建器"""

    def __init__(self):
        """初始化网络构建器"""
        self._drug_drug_network: Optional[nx.Graph] = None
        self._drug_department_bipartite: Optional[nx.Graph] = None
        self._drug_info: Dict[str, Drug] = {}  # 药品ID -> Drug对象
        self._cooccurrence_data: Dict[Tuple[str, str], Dict] = {}

    def set_drug_info(self, drug_info: Dict[str, Drug]) -> None:
        """
        设置药品信息映射

        Args:
            drug_info: 药品ID到Drug对象的映射
        """
        self._drug_info = drug_info

    def set_cooccurrence_data(
        self, cooccurrence_data: Dict[Tuple[str, str], Dict]
    ) -> None:
        """
        设置共现数据

        Args:
            cooccurrence_data: {(drug_id_1, drug_id_2): {"count": int, "departments": set, ...}, ...}
        """
        self._cooccurrence_data = cooccurrence_data

    def build_drug_drug_network(
        self, cooccurrences: Dict[Tuple[str, str], Dict], min_weight: int = 1
    ) -> nx.Graph:
        """
        构建药品×药品共现网络

        Args:
            cooccurrences: 共现数据字典
            min_weight: 最小共现次数阈值，低于此值的边将被忽略

        Returns:
            NetworkX图对象，节点为药品ID，边权重为共现次数
        """
        G = nx.Graph()

        # 添加所有药品作为节点
        for drug_id in self._drug_info:
            drug = self._drug_info[drug_id]
            G.add_node(
                drug_id,
                name=drug.name,
                category=drug.category,
                department=drug.department,
            )

        # 添加共现边（权重为共现次数）
        for (drug_1, drug_2), data in cooccurrences.items():
            weight = data.get("count", 1)
            if weight >= min_weight and drug_1 in G and drug_2 in G:
                departments = data.get("departments", set())
                G.add_edge(
                    drug_1,
                    drug_2,
                    weight=weight,
                    departments=list(departments),
                    n_departments=len(departments),
                )

        self._drug_drug_network = G
        return G

    def build_drug_department_bipartite_graph(
        self,
        cooccurrences: Dict[Tuple[str, str], Dict],
        department_usage: Dict[str, Set[str]],
    ) -> nx.Graph:
        """
        构建药品-科室二部图

        Args:
            cooccurrences: 共现数据字典
            department_usage: {科室名: {药品ID集合}}

        Returns:
            二部图，节点包括药品节点（type="drug"）和科室节点（type="department"）
        """
        B = nx.Graph()

        # 添加药品节点
        for drug_id in self._drug_info:
            drug = self._drug_info[drug_id]
            B.add_node(
                drug_id,
                bipartite=0,
                node_type="drug",
                name=drug.name,
                category=drug.category,
            )

        # 添加科室节点
        all_departments: Set[str] = set()
        for depts in department_usage.values():
            all_departments.update(depts)

        for dept in all_departments:
            B.add_node(dept, bipartite=1, node_type="department")

        # 添加药品-科室边（权重为该药品在该科室的使用次数）
        for dept, drug_ids in department_usage.items():
            if dept not in B:
                B.add_node(dept, bipartite=1, node_type="department")

            for drug_id in drug_ids:
                if drug_id in B:
                    # 统计该药品在该科室的出现次数
                    count = sum(
                        1
                        for (d1, d2), data in cooccurrences.items()
                        if drug_id in (d1, d2)
                        and dept in data.get("departments", set())
                    )
                    # 也统计直接使用
                    direct_count = sum(
                        1
                        for (d1, d2), data in self._cooccurrence_data.items()
                        if drug_id in (d1, d2)
                        and dept in data.get("departments", set())
                    )
                    weight = max(count, direct_count, 1)
                    B.add_edge(drug_id, dept, weight=weight, relationship="used_in")

        self._drug_department_bipartite = B
        return B

    def add_edge_weight(self, G: nx.Graph, weight_attr: str = "weight") -> nx.Graph:
        """
        确保图中边的权重属性存在

        Args:
            G: NetworkX图对象
            weight_attr: 权重属性名

        Returns:
            处理后的图对象
        """
        for u, v, data in G.edges(data=True):
            if weight_attr not in data:
                data[weight_attr] = 1

        return G

    def get_network_stats(self, G: Optional[nx.Graph] = None) -> NetworkStats:
        """
        计算网络统计量

        Args:
            G: 要计算统计量的图，如果为None则使用内部存储的药品共现网络

        Returns:
            NetworkStats对象
        """
        if G is None:
            G = self._drug_drug_network

        if G is None or len(G) == 0:
            return NetworkStats(
                node_count=0,
                edge_count=0,
                density=0.0,
                avg_degree=0.0,
                total_cooccurrences=0,
            )

        node_count = G.number_of_nodes()
        edge_count = G.number_of_edges()
        density = nx.density(G) if node_count > 0 else 0.0

        # 计算平均度数
        degrees = [d for n, d in G.degree()]
        avg_degree = sum(degrees) / len(degrees) if degrees else 0.0

        # 计算总共现次数（边的权重之和）
        total_cooccurrences = sum(
            data.get("weight", 1) for u, v, data in G.edges(data=True)
        )

        return NetworkStats(
            node_count=node_count,
            edge_count=edge_count,
            density=density,
            avg_degree=avg_degree,
            total_cooccurrences=total_cooccurrences,
        )

    def save_graph(
        self, G: nx.Graph, output_path: str, format: str = "graphml"
    ) -> None:
        """
        保存图为指定格式

        Args:
            G: NetworkX图对象
            output_path: 输出文件路径
            format: 格式类型，支持 "graphml", "gexf", "gml"
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # GraphML不支持list类型，需要转换
        if format == "graphml":
            G_safe = _make_graphml_safe(G)
            nx.write_graphml(G_safe, str(output_path))
        elif format == "gexf":
            G_safe = _make_graphml_safe(G)
            nx.write_gexf(G_safe, str(output_path))
        elif format == "gml":
            nx.write_gml(G, str(output_path))
        else:
            raise ValueError(
                f"Unsupported format: {format}. Supported: graphml, gexf, gml"
            )

    def load_graph(self, input_path: str, format: str = "graphml") -> nx.Graph:
        """
        从文件加载图

        Args:
            input_path: 输入文件路径
            format: 格式类型

        Returns:
            NetworkX图对象
        """
        input_path = Path(input_path)

        if not input_path.exists():
            raise FileNotFoundError(f"Graph file not found: {input_path}")

        if format == "graphml":
            return nx.read_graphml(str(input_path))
        elif format == "gexf":
            return nx.read_gexf(str(input_path))
        elif format == "gml":
            return nx.read_gml(str(input_path))
        else:
            raise ValueError(
                f"Unsupported format: {format}. Supported: graphml, gexf, gml"
            )

    def get_drug_drug_network(self) -> Optional[nx.Graph]:
        """获取药品共现网络"""
        return self._drug_drug_network

    def get_drug_department_bipartite(self) -> Optional[nx.Graph]:
        """获取药品-科室二部图"""
        return self._drug_department_bipartite

    def get_degree_distribution(self, G: Optional[nx.Graph] = None) -> Dict[str, int]:
        """
        获取度数分布

        Args:
            G: 图对象，如果为None则使用内部存储的药品共现网络

        Returns:
            {drug_id: degree, ...}
        """
        if G is None:
            G = self._drug_drug_network

        if G is None:
            return {}

        return {node: G.degree(node) for node in G.nodes()}

    def get_top_hub_drugs(
        self, n: int = 10, G: Optional[nx.Graph] = None
    ) -> List[Tuple[str, int]]:
        """
        获取度数最高的n个药品（可能的"万能辅助用药"）

        Args:
            n: 返回数量
            G: 图对象

        Returns:
            [(drug_id, degree), ...] 按度数降序排列
        """
        degree_dist = self.get_degree_distribution(G)
        return sorted(degree_dist.items(), key=lambda x: -x[1])[:n]
