"""
社区发现算法模块
使用Louvain算法识别药品「社交圈」
"""

import networkx as nx
from typing import Dict, List, Set, Tuple, Optional
from collections import Counter

from .data_models import Drug, SocialCircle, CommunityStats


class CommunityDetector:
    """药品社交圈社区发现器"""

    def __init__(self):
        """初始化社区检测器"""
        self._graph: Optional[nx.Graph] = None
        self._drug_info: Dict[str, Drug] = {}
        self._communities: Optional[List[Set[str]]] = None
        self._community_id_map: Dict[str, int] = {}  # drug_id -> community_id
        self._partition: Optional[Dict[str, int]] = None  # drug_id -> community_id

    def set_graph(self, G: nx.Graph) -> None:
        """
        设置要分析的图

        Args:
            G: NetworkX图对象（药品共现网络）
        """
        self._graph = G

    def set_drug_info(self, drug_info: Dict[str, Drug]) -> None:
        """
        设置药品信息映射

        Args:
            drug_info: 药品ID到Drug对象的映射
        """
        self._drug_info = drug_info

    def detect_communities_louvain(self, weight_attr: str = "weight") -> List[Set[str]]:
        """
        使用Louvain算法检测社区

        Args:
            weight_attr: 边权重属性名

        Returns:
            社区列表，每个社区是一个药品ID集合
        """
        if self._graph is None:
            raise ValueError("Graph not set. Call set_graph() first.")

        # 使用NetworkX的Louvain算法
        from networkx.algorithms.community import louvain_communities

        # 获取社区划分
        communities = louvain_communities(
            self._graph, weight=weight_attr, resolution=1.0, seed=42
        )

        # 转换为普通集合列表
        communities = [set(c) for c in communities]

        # 按社区大小降序排列
        communities = sorted(communities, key=len, reverse=True)

        # 存储社区划分
        self._communities = communities
        self._partition = {}

        for idx, community in enumerate(communities):
            for drug_id in community:
                self._partition[drug_id] = idx
                self._community_id_map[drug_id] = idx

        return communities

    def get_community_stats(
        self, community: Optional[Set[str]] = None
    ) -> Optional[CommunityStats]:
        """
        计算指定社区的统计量

        Args:
            community: 社区（药品ID集合），如果为None则计算第一个社区

        Returns:
            CommunityStats对象
        """
        if self._graph is None or self._communities is None:
            raise ValueError(
                "Communities not detected. Call detect_communities_louvain() first."
            )

        if community is None:
            community = self._communities[0] if self._communities else set()

        # 计算内部边数
        internal_edges = 0
        for u, v in self._graph.edges():
            if u in community and v in community:
                internal_edges += 1

        # 计算内部密度
        n = len(community)
        max_edges = n * (n - 1) / 2 if n > 1 else 1
        internal_density = internal_edges / max_edges if max_edges > 0 else 0.0

        # 计算度中心性
        degree_centrality = nx.degree_centrality(self._graph)
        avg_degree_centrality = (
            sum(degree_centrality.get(drug_id, 0) for drug_id in community) / n
            if n > 0
            else 0.0
        )

        # 统计主要药品类别
        categories = []
        for drug_id in community:
            if drug_id in self._drug_info:
                categories.append(self._drug_info[drug_id].category)

        category_counts = Counter(categories)
        main_categories = [cat for cat, _ in category_counts.most_common(3)]

        # 获取社区ID
        sample_drug = next(iter(community), None)
        community_id = (
            str(self._community_id_map.get(sample_drug, 0)) if sample_drug else "0"
        )

        return CommunityStats(
            community_id=community_id,
            size=n,
            internal_edges=internal_edges,
            internal_density=internal_density,
            avg_degree_centrality=avg_degree_centrality,
            main_categories=main_categories,
        )

    def get_all_community_stats(self) -> List[CommunityStats]:
        """
        获取所有社区的统计量

        Returns:
            CommunityStats列表
        """
        if self._communities is None:
            raise ValueError(
                "Communities not detected. Call detect_communities_louvain() first."
            )

        return [self.get_community_stats(community) for community in self._communities]

    def get_inter_community_edges(self) -> List[Tuple[str, str, Dict]]:
        """
        获取社群间的连接边

        Returns:
            [(drug_id_1, drug_id_2, edge_data), ...]
        """
        if self._graph is None or self._communities is None or self._partition is None:
            raise ValueError(
                "Communities not detected. Call detect_communities_louvain() first."
            )

        inter_community_edges = []

        for u, v, data in self._graph.edges(data=True):
            community_u = self._partition.get(u, -1)
            community_v = self._partition.get(v, -1)

            if community_u != community_v:
                inter_community_edges.append((u, v, data))

        return inter_community_edges

    def get_inter_community_summary(self) -> Dict:
        """
        获取社群间连接的汇总信息

        Returns:
            包含跨社群连接统计的字典
        """
        if self._communities is None:
            raise ValueError(
                "Communities not detected. Call detect_communities_louvain() first."
            )

        inter_edges = self.get_inter_community_edges()

        # 按社群对统计
        edge_count_between_communities = Counter()
        for u, v, _ in inter_edges:
            comm_u = self._partition.get(u, -1)
            comm_v = self._partition.get(v, -1)
            edge_count_between_communities[(comm_u, comm_v)] += 1

        return {
            "total_inter_community_edges": len(inter_edges),
            "num_communities": len(self._communities),
            "edges_between_communities": dict(edge_count_between_communities),
        }

    def label_communities(self) -> List[SocialCircle]:
        """
        为每个社区生成语义标签

        Returns:
            SocialCircle列表，每个社区对应一个社交圈
        """
        if self._communities is None or self._drug_info is None:
            raise ValueError(
                "Communities not detected. Call detect_communities_louvain() first."
            )

        social_circles = []

        for idx, community in enumerate(self._communities):
            # 获取社区内的药品对象
            drugs = [
                self._drug_info[drug_id]
                for drug_id in community
                if drug_id in self._drug_info
            ]

            # 统计科室分布
            departments: Set[str] = set()
            for drug in drugs:
                departments.add(drug.department)

            # 基于主要类别和科室生成标签
            label = self._generate_community_label(drugs, departments)

            # 计算风险评分（基于内部密度和跨社群连接）
            risk_score = self._calculate_community_risk(idx, community, drugs)

            circle = SocialCircle(
                circle_id=f"circle_{idx}",
                drugs=drugs,
                department_cluster=departments,
                risk_score=risk_score,
                label=label,
            )

            social_circles.append(circle)

        # 按风险评分降序排列
        social_circles.sort(key=lambda x: x.risk_score, reverse=True)

        return social_circles

    def _generate_community_label(
        self, drugs: List[Drug], departments: Set[str]
    ) -> str:
        """
        生成社区语义标签

        Args:
            drugs: 社区内的药品列表
            departments: 涉及的科室集合

        Returns:
            语义标签字符串
        """
        # 统计类别分布
        category_counts = Counter(drug.category for drug in drugs)
        main_category = (
            category_counts.most_common(1)[0][0] if category_counts else "未知"
        )

        # 统计科室分布
        dept_counts = Counter(drug.department for drug in drugs)
        main_dept = dept_counts.most_common(1)[0][0] if dept_counts else "未知"

        # 判断是否为跨科室社区
        is_cross_department = len(departments) > 2

        # 生成标签
        if is_cross_department:
            return f"跨科室用药圈({main_category})"
        elif len(departments) == 1:
            return f"{main_dept}用药圈"
        else:
            return f"{main_category}用药圈"

    def _calculate_community_risk(
        self, community_idx: int, community: Set[str], drugs: List[Drug]
    ) -> float:
        """
        计算社区的风险评分

        Args:
            community_idx: 社区索引
            community: 社区（药品ID集合）
            drugs: 社区内的药品对象

        Returns:
            风险评分 0-100
        """
        if self._graph is None:
            return 0.0

        # 基于内部密度计算风险（密度过高可能表示异常聚集）
        internal_edges = sum(
            1 for u, v in self._graph.edges() if u in community and v in community
        )

        n = len(community)
        max_edges = n * (n - 1) / 2 if n > 1 else 1
        internal_density = internal_edges / max_edges if max_edges > 0 else 0.0

        # 基于跨社群连接计算风险（连接过多可能表示广泛联合用药风险）
        partition = self._partition or {}
        cross_edges = sum(
            1
            for u, v in self._graph.edges()
            if (u in community and partition.get(v) != community_idx)
            or (v in community and partition.get(u) != community_idx)
        )

        # 风险评分计算
        # 高内部密度 + 高跨社群连接 = 高风险
        density_risk = min(internal_density * 50, 50)  # 最高50分
        connection_risk = min(cross_edges * 2, 30)  # 最高30分

        # 类别风险（某些药品类别天然风险较高）
        category_risk = 0.0
        high_risk_categories = {"抗生素", "止痛药", "激素类", "精神类"}
        for drug in drugs:
            if drug.category in high_risk_categories:
                category_risk += 5
        category_risk = min(category_risk, 20)  # 最高20分

        total_risk = density_risk + connection_risk + category_risk
        return min(total_risk, 100.0)

    def get_communities(self) -> Optional[List[Set[str]]]:
        """获取检测到的社区列表"""
        return self._communities

    def get_community_for_drug(self, drug_id: str) -> Optional[int]:
        """
        获取指定药品所属的社区ID

        Args:
            drug_id: 药品ID

        Returns:
            社区ID，如果药品不在任何社区中则返回None
        """
        return self._community_id_map.get(drug_id)

    def get_drugs_in_community(self, community_id: int) -> List[str]:
        """
        获取指定社区内的所有药品ID

        Args:
            community_id: 社区ID

        Returns:
            药品ID列表
        """
        if self._communities is None:
            return []

        if community_id < 0 or community_id >= len(self._communities):
            return []

        return list(self._communities[community_id])
