"""
网络可视化模块
提供ASCII艺术风格网络图输出和GEXF格式导出
"""

import json
import networkx as nx
from typing import Dict, List, Optional, Set, Tuple
from pathlib import Path

from .data_models import Drug


def _make_gexf_safe(G: nx.Graph) -> nx.Graph:
    """
    将图转换为GEXF兼容格式（处理不支持的类型）

    Args:
        G: 原始图对象

    Returns:
        转换后的图对象
    """
    H = G.copy()

    for node in H.nodes():
        for key, value in H.nodes[node].items():
            if isinstance(value, list):
                H.nodes[node][key] = json.dumps(value)
            elif not isinstance(value, (str, int, float, bool)):
                H.nodes[node][key] = str(value)

    for u, v, data in H.edges(data=True):
        for key, value in data.items():
            if isinstance(value, list):
                H.edges[u, v][key] = json.dumps(value)
            elif not isinstance(value, (str, int, float, bool)):
                H.edges[u, v][key] = str(value)

    return H


class NetworkVisualizer:
    """药品社交网络可视化器"""

    def __init__(self):
        """初始化可视化器"""
        self._graph: Optional[nx.Graph] = None
        self._drug_info: Dict[str, Drug] = {}
        self._communities: Optional[List[Set[str]]] = None
        self._partition: Optional[Dict[str, int]] = None

    def set_graph(self, G: nx.Graph) -> None:
        """
        设置要可视化的图

        Args:
            G: NetworkX图对象
        """
        self._graph = G

    def set_drug_info(self, drug_info: Dict[str, Drug]) -> None:
        """
        设置药品信息映射

        Args:
            drug_info: 药品ID到Drug对象的映射
        """
        self._drug_info = drug_info

    def set_communities(
        self, communities: List[Set[str]], partition: Dict[str, int]
    ) -> None:
        """
        设置社区划分信息

        Args:
            communities: 社区列表
            partition: 药品ID到社区ID的映射
        """
        self._communities = communities
        self._partition = partition

    def ascii_network(
        self, max_nodes: int = 30, width: int = 80, show_weights: bool = False
    ) -> str:
        """
        生成ASCII艺术风格的迷你网络图

        Args:
            max_nodes: 最大显示节点数（按度数排序）
            width: 输出宽度
            show_weights: 是否显示边权重

        Returns:
            ASCII网络图字符串
        """
        if self._graph is None or len(self._graph) == 0:
            return "图为空，请先构建网络"

        G = self._graph

        # 按度数排序，选择度数最高的节点
        degree_sorted = sorted(G.degree(), key=lambda x: -x[1])
        top_nodes = [node for node, _ in degree_sorted[:max_nodes]]
        top_nodes_set = set(top_nodes)

        # 计算布局（使用简化的同心圆布局）
        self._compute_concentric_layout(top_nodes, top_nodes_set)

        # 生成ASCII图
        lines = []
        lines.append("=" * width)
        lines.append("药品社交网络拓扑图 (ASCII)")
        lines.append("=" * width)

        # 按社区分组显示
        if self._communities is not None and self._partition is not None:
            lines.append("")
            lines.append("【社区分布】")
            community_nodes: Dict[int, List[str]] = {}
            for node in top_nodes:
                comm_id = self._partition.get(node, -1)
                if comm_id not in community_nodes:
                    community_nodes[comm_id] = []
                community_nodes[comm_id].append(node)

            for comm_id in sorted(community_nodes.keys()):
                nodes = community_nodes[comm_id]
                node_names = []
                for n in nodes[:10]:  # 限制每个社区显示10个
                    name = self._get_drug_name(n)
                    node_names.append(name)
                if len(nodes) > 10:
                    node_names.append(f"...+{len(nodes) - 10}个")
                lines.append(f"  社区{comm_id}: [{', '.join(node_names)}]")

        # 显示网络统计
        lines.append("")
        lines.append("【网络统计】")
        lines.append(f"  节点数: {G.number_of_nodes()}")
        lines.append(f"  边数: {G.number_of_edges()}")
        lines.append(f"  密度: {nx.density(G):.4f}")

        # 显示度数最高的节点
        lines.append("")
        lines.append("【核心节点 (Top 10 度数)】")
        hub_nodes = degree_sorted[:10]
        for i, (node, degree) in enumerate(hub_nodes, 1):
            name = self._get_drug_name(node)
            weight_sum = sum(
                G[node][neighbor].get("weight", 1) for neighbor in G.neighbors(node)
            )
            lines.append(f"  {i:2}. {name:<12} 度数:{degree:3} 权重总和:{weight_sum:4}")

        # 生成简化的ASCII拓扑图
        lines.append("")
        lines.append("【网络拓扑 (简化视图)】")

        # 构建邻接信息
        adj_display = {}
        for node in top_nodes[:15]:  # 最多显示15个节点的连接
            name = self._get_drug_short_name(node)
            neighbors = [
                self._get_drug_short_name(nb)
                for nb in G.neighbors(node)
                if nb in top_nodes_set
            ][:5]  # 最多显示5个邻居
            if neighbors:
                adj_display[name] = neighbors

        # 打印邻接表
        for node_name, neighbors in adj_display.items():
            neighbor_str = ", ".join(neighbors)
            lines.append(f"  {node_name} ──→ [{neighbor_str}]")

        # 显示边权重分布
        if show_weights:
            lines.append("")
            lines.append("【边权重分布】")
            weights = [G[u][v].get("weight", 1) for u, v in G.edges()]
            if weights:
                weight_count: Dict[int, int] = {}
                for w in weights:
                    weight_count[w] = weight_count.get(w, 0) + 1
                for w in sorted(weight_count.keys(), reverse=True)[:5]:
                    lines.append(f"  权重={w}: {weight_count[w]}条边")

        lines.append("=" * width)
        return "\n".join(lines)

    def _compute_concentric_layout(
        self, nodes: List[str], nodes_set: Set[str]
    ) -> Dict[str, Tuple[float, float]]:
        """
        计算同心圆布局

        Args:
            nodes: 节点列表
            nodes_set: 节点集合

        Returns:
            {节点ID: (x, y)} 坐标字典
        """
        layout: Dict[str, Tuple[float, float]] = {}

        if not nodes:
            return layout

        # 按社区分层
        if self._partition is not None:
            community_order: Dict[int, List[str]] = {}
            for node in nodes:
                comm_id = self._partition.get(node, -1)
                if comm_id not in community_order:
                    community_order[comm_id] = []
                community_order[comm_id].append(node)

            # 同心圆布局
            radius = 5.0
            for comm_id, comm_nodes in community_order.items():
                n = len(comm_nodes)
                for i, node in enumerate(comm_nodes):
                    angle = 2 * 3.14159 * i / n if n > 0 else 0
                    x = radius * (comm_id + 1) * 0.5 * (1 + 0.3 * (i % 2))
                    y = radius * (comm_id + 1) * 0.5 * (1 + 0.3 * ((i + 1) % 2))
                    layout[node] = (x, y)
        else:
            # 无社区信息时使用简单圆形布局
            n = len(nodes)
            for i, node in enumerate(nodes):
                angle = 2 * 3.14159 * i / n
                x = 5.0 + 3.0 * (angle / (2 * 3.14159))
                y = 5.0 + 3.0 * ((i % 3) - 1)
                layout[node] = (x, y)

        return layout

    def _get_drug_name(self, drug_id: str) -> str:
        """获取药品显示名称"""
        if drug_id in self._drug_info:
            return self._drug_info[drug_id].name
        return drug_id

    def _get_drug_short_name(self, drug_id: str) -> str:
        """获取药品短名称（最多8字符）"""
        name = self._get_drug_name(drug_id)
        if len(name) > 8:
            return name[:7] + "."
        return name

    def export_gexf(self, output_path: str) -> str:
        """
        导出图为GEXF格式，供Gephi使用

        Args:
            output_path: 输出文件路径

        Returns:
            输出文件路径
        """
        if self._graph is None:
            raise ValueError("Graph not set. Call set_graph() first.")

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 转换为GEXF兼容格式
        G_safe = _make_gexf_safe(self._graph)
        nx.write_gexf(G_safe, str(output_path))

        return str(output_path)

    def export_gexf_with_communities(
        self, output_path: str, community_attr: str = "community"
    ) -> str:
        """
        导出图为GEXF格式，包含社区颜色信息

        Args:
            output_path: 输出文件路径
            community_attr: 社区属性名

        Returns:
            输出文件路径
        """
        if self._graph is None:
            raise ValueError("Graph not set. Call set_graph() first.")

        if self._partition is None:
            return self.export_gexf(output_path)

        # 为节点添加社区属性和颜色属性
        G = self._graph.copy()
        for node in G.nodes():
            comm_id = self._partition.get(node, -1)
            G.nodes[node][community_attr] = comm_id

            # 添加颜色（按社区）- 使用GEXF兼容的color属性
            colors = [
                "255,107,107",  # 红色
                "78,205,196",  # 青色
                "69,183,209",  # 蓝色
                "255,160,122",  # 橙色
                "152,216,200",  # 绿色
                "247,220,111",  # 黄色
                "187,143,206",  # 紫色
                "133,193,226",  # 浅蓝色
            ]
            color_idx = comm_id % len(colors)
            color_rgb = colors[color_idx].split(",")
            G.nodes[node]["color_r"] = int(color_rgb[0])
            G.nodes[node]["color_g"] = int(color_rgb[1])
            G.nodes[node]["color_b"] = int(color_rgb[2])

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        G_safe = _make_gexf_safe(G)
        nx.write_gexf(G_safe, str(output_path))

        return str(output_path)

    def get_community_color_map(self) -> Dict[int, str]:
        """
        获取社区颜色映射

        Returns:
            {社区ID: 颜色代码}
        """
        colors = [
            "#FF6B6B",  # 红色
            "#4ECDC4",  # 青色
            "#45B7D1",  # 蓝色
            "#FFA07A",  # 橙色
            "#98D8C8",  # 绿色
            "#F7DC6F",  # 黄色
            "#BB8FCE",  # 紫色
            "#85C1E2",  # 浅蓝色
        ]

        color_map: Dict[int, str] = {}
        if self._communities is not None:
            for i in range(len(self._communities)):
                color_map[i] = colors[i % len(colors)]

        return color_map

    def get_topology_summary(self) -> str:
        """
        获取网络拓扑摘要（用于快速查看）

        Returns:
            拓扑摘要字符串
        """
        if self._graph is None:
            return "图为空"

        G = self._graph
        lines = []

        # 基本统计
        lines.append(f"网络: {G.number_of_nodes()}节点, {G.number_of_edges()}边")

        # 连通分量
        components = list(nx.connected_components(G))
        if len(components) > 1:
            lines.append(f"连通分量: {len(components)}个")
            for i, comp in enumerate(sorted(components, key=len, reverse=True)[:3]):
                lines.append(f"  - 分量{i + 1}: {len(comp)}节点")
        else:
            lines.append("网络: 连通")

        # 直径（对于小网络）
        if G.number_of_nodes() <= 50 and nx.is_connected(G):
            try:
                diameter = nx.diameter(G)
                lines.append(f"直径: {diameter}")
            except Exception:
                pass

        # 平均路径长度
        if G.number_of_nodes() <= 100 and nx.is_connected(G):
            try:
                avg_path = nx.average_shortest_path_length(G)
                lines.append(f"平均路径长度: {avg_path:.2f}")
            except Exception:
                pass

        return ", ".join(lines)


def ascii_network(
    G: nx.Graph,
    drug_info: Optional[Dict[str, Drug]] = None,
    communities: Optional[List[Set[str]]] = None,
    partition: Optional[Dict[str, int]] = None,
) -> str:
    """
    便捷函数：生成ASCII网络图

    Args:
        G: NetworkX图对象
        drug_info: 药品信息映射
        communities: 社区列表
        partition: 社区划分

    Returns:
        ASCII网络图字符串
    """
    visualizer = NetworkVisualizer()
    visualizer.set_graph(G)
    if drug_info:
        visualizer.set_drug_info(drug_info)
    if communities and partition:
        visualizer.set_communities(communities, partition)
    return visualizer.ascii_network()
