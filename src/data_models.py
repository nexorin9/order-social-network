"""
数据模型定义模块
定义药品、医嘱、科室、共现记录等数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Set, Tuple


@dataclass
class Drug:
    """药品模型"""

    drug_id: str
    name: str
    category: str  # 药品分类，如"心脑血管"、"抗生素"、"止痛药"等
    department: str  # 主要使用科室

    def to_dict(self) -> Dict:
        return {
            "drug_id": self.drug_id,
            "name": self.name,
            "category": self.category,
            "department": self.department,
        }


@dataclass
class Order:
    """医嘱模型"""

    order_id: str
    patient_id: str
    department: str  # 开具医嘱的科室
    drug_id: str
    timestamp: datetime

    def to_dict(self) -> Dict:
        return {
            "order_id": self.order_id,
            "patient_id": self.patient_id,
            "department": self.department,
            "drug_id": self.drug_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


@dataclass
class CoOccurrence:
    """跨科室共现记录模型"""

    drug_pair: Tuple[str, str]  # 药品对 (drug_id_1, drug_id_2)
    count: int  # 共现次数
    departments: Set[str]  # 涉及的科室集合
    first_seen: datetime
    last_seen: datetime

    def to_dict(self) -> Dict:
        return {
            "drug_pair": f"{self.drug_pair[0]}-{self.drug_pair[1]}",
            "count": self.count,
            "departments": list(self.departments),
            "first_seen": self.first_seen.isoformat() if self.first_seen else None,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
        }


@dataclass
class SocialCircle:
    """药品社交圈模型"""

    circle_id: str
    drugs: List[Drug]  # 圈内的药品列表
    department_cluster: Set[str]  # 主要科室集群
    risk_score: float = 0.0  # 风险评分 0-100
    label: str = ""  # 语义标签，如"心内科用药圈"

    def to_dict(self) -> Dict:
        return {
            "circle_id": self.circle_id,
            "drugs": [d.to_dict() for d in self.drugs],
            "department_cluster": list(self.department_cluster),
            "risk_score": self.risk_score,
            "label": self.label,
        }


@dataclass
class Anomaly:
    """异常检测结果模型"""

    anomaly_id: str
    anomaly_type: str  # "high_degree", "abnormal_clustering", "cross_department"
    description: str
    related_drugs: List[str]  # 相关的药品ID列表
    risk_score: float  # 风险评分 0-100
    details: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "anomaly_id": self.anomaly_id,
            "anomaly_type": self.anomaly_type,
            "description": self.description,
            "related_drugs": self.related_drugs,
            "risk_score": self.risk_score,
            "details": self.details,
        }


@dataclass
class NetworkStats:
    """网络统计量模型"""

    node_count: int  # 节点数（药品数）
    edge_count: int  # 边数（共现关系数）
    density: float  # 网络密度
    avg_degree: float  # 平均度数
    total_cooccurrences: int  # 总共现次数

    def to_dict(self) -> Dict:
        return {
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "density": self.density,
            "avg_degree": self.avg_degree,
            "total_cooccurrences": self.total_cooccurrences,
        }


@dataclass
class CommunityStats:
    """社群统计量模型"""

    community_id: str
    size: int  # 社群内药品数
    internal_edges: int  # 内部边数
    internal_density: float  # 内部密度
    avg_degree_centrality: float  # 平均度中心性
    main_categories: List[str]  # 主要药品类别

    def to_dict(self) -> Dict:
        return {
            "community_id": self.community_id,
            "size": self.size,
            "internal_edges": self.internal_edges,
            "internal_density": self.internal_density,
            "avg_degree_centrality": self.avg_degree_centrality,
            "main_categories": self.main_categories,
        }
