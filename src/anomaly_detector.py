"""
异常检测模块
检测高度数异常节点、异常聚集模式和跨科室异常共现
"""

import networkx as nx
import numpy as np
from typing import Dict, List, Optional
from collections import Counter

from .data_models import Drug, Anomaly


class AnomalyDetector:
    """药品网络异常检测器"""

    def __init__(self):
        """初始化异常检测器"""
        self._graph: Optional[nx.Graph] = None
        self._drug_info: Dict[str, Drug] = {}
        self._anomalies: List[Anomaly] = []
        self._high_degree_threshold: float = 2.0  # 度数阈值（标准差倍数）
        self._clustering_threshold: float = 0.1  # 聚集系数阈值
        self._cross_dept_ratio_threshold: float = 0.5  # 跨科室比例阈值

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

    def detect_high_degree_nodes(
        self, threshold_multiplier: float = 2.0
    ) -> List[Anomaly]:
        """
        检测度数异常高的节点（可能是「万能辅助用药」）

        高度数节点指的是与大量其他药品有共现关系的药品，
        可能表示过度使用或不合理联合用药。

        Args:
            threshold_multiplier: 阈值乘数，度数超过均值 + multiplier * 标准差视为异常

        Returns:
            Anomaly列表
        """
        if self._graph is None:
            raise ValueError("Graph not set. Call set_graph() first.")

        anomalies = []
        degrees = dict(self._graph.degree())

        if not degrees:
            return anomalies

        # 计算度数统计
        degree_values = list(degrees.values())
        mean_degree = np.mean(degree_values)
        std_degree = np.std(degree_values)

        # 避免标准差为0的情况
        if std_degree == 0:
            std_degree = 1.0

        threshold = mean_degree + threshold_multiplier * std_degree

        # 检测高度数异常节点
        for drug_id, degree in degrees.items():
            if degree > threshold:
                drug = self._drug_info.get(drug_id)
                drug_name = drug.name if drug else drug_id

                # 计算该节点的总共现次数
                total_cooccurrences = sum(
                    data.get("weight", 1)
                    for _, _, data in self._graph.edges(drug_id, data=True)
                )

                # 计算跨科室比例
                cross_dept_count = 0
                for _, _, data in self._graph.edges(drug_id, data=True):
                    n_depts = data.get("n_departments", 1)
                    if n_depts > 1:
                        cross_dept_count += 1

                cross_dept_ratio = cross_dept_count / degree if degree > 0 else 0

                # 计算风险评分
                risk_score = self.calculate_risk_score(
                    anomaly_type="high_degree",
                    degree=degree,
                    mean_degree=mean_degree,
                    cross_dept_ratio=cross_dept_ratio,
                    total_cooccurrences=total_cooccurrences,
                )

                # 生成描述
                if cross_dept_ratio > 0.5:
                    description = (
                        f"「{drug_name}」在{degree}个药品中高度共现，"
                        f"其中{cross_dept_count}个为跨科室共现，占比{cross_dept_ratio:.1%}。"
                        f"该药可能是「万能辅助用药」，建议重点关注。"
                    )
                else:
                    description = (
                        f"「{drug_name}」与{degree}个药品存在共现关系，"
                        f"高于平均水平的{mean_degree:.1f}倍，建议评估其联合用药合理性。"
                    )

                anomaly = Anomaly(
                    anomaly_id=f"high_degree_{drug_id}",
                    anomaly_type="high_degree",
                    description=description,
                    related_drugs=[drug_id],
                    risk_score=risk_score,
                    details={
                        "degree": degree,
                        "threshold": threshold,
                        "mean_degree": mean_degree,
                        "std_degree": std_degree,
                        "total_cooccurrences": total_cooccurrences,
                        "cross_dept_ratio": cross_dept_ratio,
                        "cross_dept_count": cross_dept_count,
                    },
                )
                anomalies.append(anomaly)

        # 按风险评分降序排列
        anomalies.sort(key=lambda x: x.risk_score, reverse=True)
        return anomalies

    def detect_abnormal_clustering(self) -> List[Anomaly]:
        """
        检测聚集系数异常的节点

        聚集系数反映了一个节点的邻居之间的互联程度。
        高聚集系数可能表示药品形成紧密的「小圈子」；
        低聚集系数可能表示该药在网络中处于「桥梁」位置。

        Returns:
            Anomaly列表
        """
        if self._graph is None:
            raise ValueError("Graph not set. Call set_graph() first.")

        anomalies = []

        # 计算所有节点的聚集系数
        clustering_coeffs = nx.clustering(self._graph)

        if not clustering_coeffs:
            return anomalies

        # 计算统计量
        coeff_values = list(clustering_coeffs.values())
        mean_coeff = np.mean(coeff_values)
        std_coeff = np.std(coeff_values)

        # 避免标准差为0
        if std_coeff == 0:
            std_coeff = 1.0

        # 检测异常高的聚集系数（紧密小圈子）
        high_threshold = mean_coeff + 2.0 * std_coeff
        for drug_id, coeff in clustering_coeffs.items():
            if coeff > high_threshold:
                drug = self._drug_info.get(drug_id)
                drug_name = drug.name if drug else drug_id

                # 获取该节点的邻居
                neighbors = list(self._graph.neighbors(drug_id))

                # 计算邻居之间的边数
                neighbor_edges = 0
                for i, n1 in enumerate(neighbors):
                    for n2 in neighbors[i + 1 :]:
                        if self._graph.has_edge(n1, n2):
                            neighbor_edges += 1

                # 邻居对的最大可能边数
                max_possible = (
                    len(neighbors) * (len(neighbors) - 1) / 2
                    if len(neighbors) > 1
                    else 1
                )
                density = neighbor_edges / max_possible if max_possible > 0 else 0

                # 计算风险评分
                risk_score = self.calculate_risk_score(
                    anomaly_type="abnormal_clustering",
                    clustering_coeff=coeff,
                    mean_coeff=mean_coeff,
                    neighbor_count=len(neighbors),
                    density=density,
                )

                # 获取邻居药品名称
                neighbor_names = [
                    self._drug_info.get(n).name if self._drug_info.get(n) else n
                    for n in neighbors[:5]  # 最多5个
                ]

                description = (
                    f"「{drug_name}」的邻居药品之间高度互联（聚集系数{coeff:.3f}，"
                    f"高于平均{mean_coeff:.3f}），形成紧密的用药圈子。"
                    f"涉及药品：{', '.join(neighbor_names)}。"
                    f"建议检查是否存在不合理的固定联合用药模式。"
                )

                anomaly = Anomaly(
                    anomaly_id=f"clustering_{drug_id}",
                    anomaly_type="abnormal_clustering",
                    description=description,
                    related_drugs=[drug_id] + neighbors[:5],
                    risk_score=risk_score,
                    details={
                        "clustering_coeff": coeff,
                        "mean_clustering": mean_coeff,
                        "std_clustering": std_coeff,
                        "neighbor_count": len(neighbors),
                        "neighbor_edges": neighbor_edges,
                        "internal_density": density,
                        "threshold": high_threshold,
                    },
                )
                anomalies.append(anomaly)

        # 检测异常低的聚集系数（桥梁节点）
        low_threshold = max(0, mean_coeff - 2.0 * std_coeff)
        for drug_id, coeff in clustering_coeffs.items():
            if coeff < low_threshold and coeff > 0:  # 完全孤立节点不考虑
                drug = self._drug_info.get(drug_id)
                drug_name = drug.name if drug else drug_id

                neighbors = list(self._graph.neighbors(drug_id))

                # 检查是否连接多个不同社区/类别
                neighbor_categories = set()
                for n in neighbors:
                    if self._drug_info.get(n):
                        neighbor_categories.add(self._drug_info[n].category)

                # 计算跨类别比例
                cross_category_ratio = (
                    len(neighbor_categories) / len(neighbors) if neighbors else 0
                )

                # 如果是桥梁节点且连接多个类别，可能是合理用药
                if cross_category_ratio > 0.5 and len(neighbors) > 3:
                    risk_score = self.calculate_risk_score(
                        anomaly_type="abnormal_clustering",
                        clustering_coeff=coeff,
                        mean_coeff=mean_coeff,
                        neighbor_count=len(neighbors),
                        cross_category_ratio=cross_category_ratio,
                    )

                    description = (
                        f"「{drug_name}」在网络中充当「桥梁」角色（聚集系数{coeff:.3f}，"
                        f"低于平均{mean_coeff:.3f}），连接了{len(neighbor_categories)}个不同类别的药品。"
                        f"该药可能是合理的多科室联合用药，需要结合临床判断。"
                    )

                    anomaly = Anomaly(
                        anomaly_id=f"bridge_{drug_id}",
                        anomaly_type="abnormal_clustering",
                        description=description,
                        related_drugs=[drug_id] + neighbors[:5],
                        risk_score=risk_score,
                        details={
                            "clustering_coeff": coeff,
                            "mean_clustering": mean_coeff,
                            "neighbor_count": len(neighbors),
                            "neighbor_categories": list(neighbor_categories),
                            "cross_category_ratio": cross_category_ratio,
                            "is_bridge": True,
                        },
                    )
                    anomalies.append(anomaly)

        # 按风险评分降序排列
        anomalies.sort(key=lambda x: x.risk_score, reverse=True)
        return anomalies

    def detect_cross_department_anomalies(self) -> List[Anomaly]:
        """
        检测跨科室异常共现模式

        跨科室共现本身可能是正常行为（如会诊、多科室治疗），
        但某些特定的跨科室组合可能表示异常：
        1. 同一药品对在过多科室中同时出现
        2. 不相关科室之间的药品高度共现
        3. 高风险药品的跨科室扩散

        Returns:
            Anomaly列表
        """
        if self._graph is None:
            raise ValueError("Graph not set. Call set_graph() first.")

        anomalies = []

        # 分析每条边的跨科室情况
        for u, v, data in self._graph.edges(data=True):
            n_departments = data.get("n_departments", 1)
            departments = data.get("departments", [])
            weight = data.get("weight", 1)

            drug_u = self._drug_info.get(u)
            drug_v = self._drug_info.get(v)
            drug_u_name = drug_u.name if drug_u else u
            drug_v_name = drug_v.name if drug_v else v

            # 异常模式1：同一药品对跨过多科室
            if n_departments >= 5:
                # 检查是否涉及高风险类别
                categories = set()
                if drug_u:
                    categories.add(drug_u.category)
                if drug_v:
                    categories.add(drug_v.category)

                high_risk = categories.intersection(
                    {"抗生素", "止痛药", "激素类", "精神类", "中药注射剂"}
                )

                if high_risk:
                    risk_score = self.calculate_risk_score(
                        anomaly_type="cross_department",
                        n_departments=n_departments,
                        weight=weight,
                        is_high_risk=True,
                    )

                    description = (
                        f"「{drug_u_name}+{drug_v_name}」这一药品对在{n_departments}个科室中同时出现，"
                        f"涉及高风险类别（{', '.join(high_risk)}）。"
                        f"这种广泛联合使用可能存在系统性风险，建议药剂科重点审查。"
                    )
                else:
                    risk_score = self.calculate_risk_score(
                        anomaly_type="cross_department",
                        n_departments=n_departments,
                        weight=weight,
                        is_high_risk=False,
                    )

                    description = (
                        f"「{drug_u_name}+{drug_v_name}」这一药品对在{n_departments}个科室中同时出现，"
                        f"共现{weight}次。这种跨科室广泛联合用药需要评估合理性。"
                    )

                anomaly = Anomaly(
                    anomaly_id=f"cross_dept_{u}_{v}",
                    anomaly_type="cross_department",
                    description=description,
                    related_drugs=[u, v],
                    risk_score=risk_score,
                    details={
                        "drug_pair": (u, v),
                        "drug_pair_names": (drug_u_name, drug_v_name),
                        "n_departments": n_departments,
                        "departments": list(departments)
                        if isinstance(departments, set)
                        else departments,
                        "weight": weight,
                        "categories": list(categories),
                    },
                )
                anomalies.append(anomaly)

            # 异常模式2：不相关科室之间的药品高度共现
            if drug_u and drug_v:
                dept_u = drug_u.department
                dept_v = drug_v.department

                # 判断是否为不相关科室的组合
                unrelated_pairs = {
                    ("心内科", "肿瘤内科"),
                    ("神经内科", "消化内科"),
                    ("呼吸内科", "心内科"),
                    ("肾内科", "神经内科"),
                    ("骨科", "心内科"),
                    ("儿科", "老年科"),
                }

                # 检查是否是危险配对
                pair = (min(dept_u, dept_v), max(dept_u, dept_v))
                if pair in unrelated_pairs and weight >= 10:
                    risk_score = self.calculate_risk_score(
                        anomaly_type="cross_department",
                        is_unrelated_dept=True,
                        weight=weight,
                        dept_pair=(dept_u, dept_v),
                    )

                    description = (
                        f"「{drug_u_name}({dept_u})」和「{drug_v_name}({dept_v})」"
                        f"在非同源科室间高度共现（{weight}次）。"
                        f"这两个科室之间的联合用药需要评估是否存在科室间用药习惯差异。"
                    )

                    anomaly = Anomaly(
                        anomaly_id=f"unrelated_{u}_{v}",
                        anomaly_type="cross_department",
                        description=description,
                        related_drugs=[u, v],
                        risk_score=risk_score,
                        details={
                            "drug_pair": (u, v),
                            "departments": [dept_u, dept_v],
                            "weight": weight,
                            "is_unrelated_dept": True,
                        },
                    )
                    anomalies.append(anomaly)

        # 异常模式3：检测跨3个以上科室的「超级传播者」药品
        if self._drug_info:
            cross_dept_counts: Dict[str, int] = Counter()

            for _, _, data in self._graph.edges(data=True):
                departments = data.get("departments", set())
                for drug_id in self._graph.nodes():
                    # 统计每种药涉及多少个跨科室边
                    for u, v, edge_data in self._graph.edges(data=True):
                        if drug_id in (u, v):
                            cross_dept_counts[drug_id] = max(
                                cross_dept_counts[drug_id],
                                edge_data.get("n_departments", 1),
                            )

            for drug_id, max_cross in cross_dept_counts.items():
                if max_cross >= 6:  # 跨6个以上科室
                    drug = self._drug_info.get(drug_id)
                    drug_name = drug.name if drug else drug_id

                    risk_score = self.calculate_risk_score(
                        anomaly_type="cross_department",
                        max_cross_departments=max_cross,
                        is_super_spreader=True,
                    )

                    description = (
                        f"「{drug_name}」在跨科室共现网络中跨越{max_cross}个以上科室使用，"
                        f"具有「超级传播者」特征。需关注该药的合理性和副作用监控。"
                    )

                    anomaly = Anomaly(
                        anomaly_id=f"super_spreader_{drug_id}",
                        anomaly_type="cross_department",
                        description=description,
                        related_drugs=[drug_id],
                        risk_score=risk_score,
                        details={
                            "max_cross_departments": max_cross,
                            "is_super_spreader": True,
                        },
                    )
                    anomalies.append(anomaly)

        # 按风险评分降序排列
        anomalies.sort(key=lambda x: x.risk_score, reverse=True)
        return anomalies

    def calculate_risk_score(self, anomaly_type: str, **kwargs) -> float:
        """
        为每个异常计算风险评分（0-100）

        Args:
            anomaly_type: 异常类型
            **kwargs: 其他参数

        Returns:
            风险评分 0-100
        """
        score = 0.0

        if anomaly_type == "high_degree":
            degree = kwargs.get("degree", 0)
            mean_degree = kwargs.get("mean_degree", 1)
            cross_dept_ratio = kwargs.get("cross_dept_ratio", 0)
            total_cooccurrences = kwargs.get("total_cooccurrences", 0)

            # 基于度数偏离度计算（最高40分）
            if mean_degree > 0:
                degree_ratio = degree / mean_degree
                degree_score = min(degree_ratio * 15, 40)
            else:
                degree_score = 40

            # 基于跨科室比例计算（最高30分）
            cross_score = cross_dept_ratio * 30

            # 基于总共现次数计算（最高30分）
            cooc_score = min(total_cooccurrences / 50, 30)

            score = degree_score + cross_score + cooc_score

        elif anomaly_type == "abnormal_clustering":
            clustering_coeff = kwargs.get("clustering_coeff", 0)
            mean_coeff = kwargs.get("mean_coeff", 0)
            neighbor_count = kwargs.get("neighbor_count", 0)
            is_bridge = kwargs.get("is_bridge", False)

            if is_bridge:
                # 桥梁节点风险较低（作为信息枢纽可能是正常的）
                bridge_score = min(neighbor_count * 2, 20)
                score = bridge_score
            else:
                # 高聚集系数风险较高
                if mean_coeff > 0:
                    coeff_ratio = clustering_coeff / mean_coeff
                    coeff_score = min(coeff_ratio * 25, 50)
                else:
                    coeff_score = 30

                # 邻居数量越多风险越高（最高20分）
                neighbor_score = min(neighbor_count * 3, 20)

                # 密度越高风险越高（最高30分）
                density = kwargs.get("density", 0)
                density_score = density * 30

                score = coeff_score + neighbor_score + density_score

        elif anomaly_type == "cross_department":
            n_departments = kwargs.get("n_departments", 0)
            weight = kwargs.get("weight", 0)
            is_high_risk = kwargs.get("is_high_risk", False)
            is_super_spreader = kwargs.get("is_super_spreader", False)

            if is_super_spreader:
                max_cross = kwargs.get("max_cross_departments", 0)
                score = min(max_cross * 5, 100)
            else:
                # 跨科室数量评分（最高35分）
                dept_score = min(n_departments * 5, 35)

                # 共现次数评分（最高25分）
                cooc_score = min(weight / 2, 25)

                # 高风险类别加成（最高40分）
                risk_score = 40 if is_high_risk else 20

                score = dept_score + cooc_score + risk_score

        # 确保分数在0-100范围内
        return min(max(score, 0.0), 100.0)

    def get_anomaly_report(self) -> Dict:
        """
        生成结构化异常报告

        Returns:
            包含所有异常检测结果的字典
        """
        # 检测所有类型的异常
        high_degree_anomalies = self.detect_high_degree_nodes()
        clustering_anomalies = self.detect_abnormal_clustering()
        cross_dept_anomalies = self.detect_cross_department_anomalies()

        all_anomalies = (
            high_degree_anomalies + clustering_anomalies + cross_dept_anomalies
        )

        # 按风险评分分组
        high_risk = [a for a in all_anomalies if a.risk_score >= 70]
        medium_risk = [a for a in all_anomalies if 40 <= a.risk_score < 70]
        low_risk = [a for a in all_anomalies if a.risk_score < 40]

        # 按类型统计
        type_counts = Counter(a.anomaly_type for a in all_anomalies)

        report = {
            "summary": {
                "total_anomalies": len(all_anomalies),
                "high_risk_count": len(high_risk),
                "medium_risk_count": len(medium_risk),
                "low_risk_count": len(low_risk),
                "by_type": dict(type_counts),
            },
            "high_risk_anomalies": [a.to_dict() for a in high_risk],
            "medium_risk_anomalies": [a.to_dict() for a in medium_risk],
            "low_risk_anomalies": [a.to_dict() for a in low_risk],
            "all_anomalies": [a.to_dict() for a in all_anomalies],
        }

        return report

    def get_anomalies(self) -> List[Anomaly]:
        """
        获取所有检测到的异常

        Returns:
            Anomaly列表
        """
        # 如果还没有检测过，则执行检测
        if not self._anomalies:
            self._anomalies = (
                self.detect_high_degree_nodes()
                + self.detect_abnormal_clustering()
                + self.detect_cross_department_anomalies()
            )

        return self._anomalies

    def get_anomalies_by_type(self, anomaly_type: str) -> List[Anomaly]:
        """
        获取指定类型的异常

        Args:
            anomaly_type: 异常类型（如 "high_degree", "abnormal_clustering", "cross_department"）

        Returns:
            指定类型的异常列表
        """
        all_anomalies = self.get_anomalies()
        return [a for a in all_anomalies if a.anomaly_type == anomaly_type]

    def get_high_risk_anomalies(self, threshold: float = 70.0) -> List[Anomaly]:
        """
        获取高风险异常

        Args:
            threshold: 风险评分阈值，默认70

        Returns:
            高风险异常列表
        """
        all_anomalies = self.get_anomalies()
        return [a for a in all_anomalies if a.risk_score >= threshold]
