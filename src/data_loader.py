"""
数据加载模块
支持从CSV加载医嘱数据，支持数据清洗和预处理
"""

import csv
from datetime import datetime
from typing import List, Dict, Set, Optional, Tuple

from .data_models import Order


def load_orders_from_csv(csv_path: str) -> List[Order]:
    """
    从CSV文件读取医嘱记录

    Args:
        csv_path: CSV文件路径

    Returns:
        Order对象列表
    """
    orders = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                timestamp = datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S")
            except (ValueError, KeyError):
                # 如果时间解析失败，尝试其他格式
                try:
                    timestamp = datetime.strptime(row["timestamp"], "%Y-%m-%d")
                except (ValueError, KeyError):
                    timestamp = datetime.now()

            order = Order(
                order_id=row["order_id"],
                patient_id=row["patient_id"],
                department=row["department"],
                drug_id=row["drug_id"],
                timestamp=timestamp,
            )
            orders.append(order)
    return orders


class DataLoader:
    """数据加载和预处理封装类"""

    def __init__(self, orders: List[Order]):
        """
        初始化数据加载器

        Args:
            orders: Order对象列表
        """
        self._orders = orders
        self._all_drug_ids: Set[str] = {o.drug_id for o in orders}
        self._all_departments: Set[str] = {o.department for o in orders}

    @classmethod
    def from_csv(cls, csv_path: str) -> "DataLoader":
        """从CSV文件加载数据"""
        orders = load_orders_from_csv(csv_path)
        return cls(orders)

    @property
    def orders(self) -> List[Order]:
        """获取所有医嘱记录"""
        return self._orders

    @property
    def drug_ids(self) -> Set[str]:
        """获取所有药品ID"""
        return self._all_drug_ids

    @property
    def departments(self) -> Set[str]:
        """获取所有科室"""
        return self._all_departments

    def filter_by_date_range(
        self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None
    ) -> List[Order]:
        """
        按日期范围过滤医嘱

        Args:
            start_date: 开始日期（包含）
            end_date: 结束日期（包含）

        Returns:
            过滤后的医嘱列表
        """
        result = self._orders

        if start_date is not None:
            result = [o for o in result if o.timestamp >= start_date]

        if end_date is not None:
            result = [o for o in result if o.timestamp <= end_date]

        return result

    def filter_by_department(self, department: str) -> List[Order]:
        """
        按科室过滤医嘱

        Args:
            department: 科室名称

        Returns:
            该科室的医嘱列表
        """
        return [o for o in self._orders if o.department == department]

    def filter_by_departments(self, departments: List[str]) -> List[Order]:
        """
        按多个科室过滤医嘱

        Args:
            departments: 科室名称列表

        Returns:
            这些科室的医嘱列表
        """
        dept_set = set(departments)
        return [o for o in self._orders if o.department in dept_set]

    def filter_by_drug(self, drug_id: str) -> List[Order]:
        """
        按药品过滤医嘱

        Args:
            drug_id: 药品ID

        Returns:
            该药品的医嘱列表
        """
        return [o for o in self._orders if o.drug_id == drug_id]

    def get_drug_pairs(
        self, same_patient: bool = True, time_window_minutes: int = 60
    ) -> List[Tuple[str, str, str]]:
        """
        提取所有药品对共现记录（同一患者的药品共现）

        Args:
            same_patient: 是否要求同一患者（默认True）
            time_window_minutes: 时间窗口（分钟），同患者在此时间内的药品视为共现

        Returns:
            [(drug_id_1, drug_id_2, patient_id), ...] 药品对和患者ID
        """
        # 按患者分组
        patient_orders: Dict[str, List[Order]] = {}
        for order in self._orders:
            if order.patient_id not in patient_orders:
                patient_orders[order.patient_id] = []
            patient_orders[order.patient_id].append(order)

        # 对每个患者，按时间排序并找共现药品对
        drug_pairs: List[Tuple[str, str, str]] = []

        for patient_id, orders in patient_orders.items():
            if same_patient and len(orders) < 2:
                continue

            # 按时间排序
            orders.sort(key=lambda o: o.timestamp)

            # 找时间窗口内的药品对
            for i, order_i in enumerate(orders):
                for order_j in orders[i + 1 :]:
                    time_diff = (
                        order_j.timestamp - order_i.timestamp
                    ).total_seconds() / 60
                    if time_diff > time_window_minutes:
                        break
                    # 保持 (较小ID, 较大ID) 的顺序保证一致性
                    pair = tuple(sorted([order_i.drug_id, order_j.drug_id]))
                    drug_pairs.append((pair[0], pair[1], patient_id))

        return drug_pairs

    def get_cooccurrence_count(
        self, same_patient: bool = True, time_window_minutes: int = 60
    ) -> Dict[Tuple[str, str], Dict]:
        """
        统计药品对的共现次数和涉及科室

        Args:
            same_patient: 是否要求同一患者
            time_window_minutes: 时间窗口（分钟）

        Returns:
            {(drug_id_1, drug_id_2): {"count": int, "departments": set, "patients": set}, ...}
        """
        drug_pairs = self.get_drug_pairs(same_patient, time_window_minutes)

        cooccurrence: Dict[Tuple[str, str], Dict] = {}

        for drug_1, drug_2, patient_id in drug_pairs:
            pair = (drug_1, drug_2)
            if pair not in cooccurrence:
                cooccurrence[pair] = {
                    "count": 0,
                    "departments": set(),
                    "patients": set(),
                }

            # 获取该患者使用这两种药的科室信息
            patient_orders = [o for o in self._orders if o.patient_id == patient_id]
            for o in patient_orders:
                if o.drug_id in (drug_1, drug_2):
                    cooccurrence[pair]["departments"].add(o.department)
                    cooccurrence[pair]["patients"].add(patient_id)

            cooccurrence[pair]["count"] += 1

        return cooccurrence

    def get_drug_usage_stats(self) -> Dict[str, Dict]:
        """
        获取每个药品的使用统计

        Returns:
            {drug_id: {"count": int, "departments": set, "patients": set}, ...}
        """
        stats: Dict[str, Dict] = {}

        for order in self._orders:
            if order.drug_id not in stats:
                stats[order.drug_id] = {
                    "count": 0,
                    "departments": set(),
                    "patients": set(),
                }

            stats[order.drug_id]["count"] += 1
            stats[order.drug_id]["departments"].add(order.department)
            stats[order.drug_id]["patients"].add(order.patient_id)

        return stats

    def get_department_stats(self) -> Dict[str, Dict]:
        """
        获取每个科室的统计信息

        Returns:
            {department: {"order_count": int, "drug_count": int, "patient_count": int}, ...}
        """
        stats: Dict[str, Dict] = {}

        for order in self._orders:
            if order.department not in stats:
                stats[order.department] = {
                    "order_count": 0,
                    "drug_ids": set(),
                    "patients": set(),
                }

            stats[order.department]["order_count"] += 1
            stats[order.department]["drug_ids"].add(order.drug_id)
            stats[order.department]["patients"].add(order.patient_id)

        # 转换set为count
        return {
            dept: {
                "order_count": data["order_count"],
                "drug_count": len(data["drug_ids"]),
                "patient_count": len(data["patients"]),
            }
            for dept, data in stats.items()
        }
