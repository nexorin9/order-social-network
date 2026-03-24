"""
模拟数据生成器
生成跨科室医嘱模拟数据，用于开发和测试
"""

import csv
import random
from datetime import datetime, timedelta
from typing import List, Dict
from pathlib import Path


# 科室列表
DEPARTMENTS = [
    "心内科",
    "神经内科",
    "呼吸内科",
    "消化内科",
    "内分泌科",
    "肾脏内科",
    "血液内科",
    "肿瘤内科",
    "骨科",
    "普外科",
    "泌尿外科",
    "神经外科",
]

# 药品定义：(drug_id, 名称, 类别, 主要科室)
DRUGS_DATA = [
    # 心内科用药
    ("D001", "阿司匹林", "心脑血管", "心内科"),
    ("D002", "氯吡格雷", "抗血小板", "心内科"),
    ("D003", "阿托伐他汀", "调脂药", "心内科"),
    ("D004", "美托洛尔", "β受体阻滞剂", "心内科"),
    ("D005", "贝那普利", "ACE抑制剂", "心内科"),
    ("D006", "氨氯地平", "钙通道阻滞剂", "心内科"),
    # 神经内科用药
    ("D007", "奥氮平", "抗精神病", "神经内科"),
    ("D008", "利培酮", "抗精神病", "神经内科"),
    ("D009", "多奈哌齐", " cholinesterase抑制剂", "神经内科"),
    ("D010", "尼麦角林", "脑血管扩张剂", "神经内科"),
    # 呼吸内科用药
    ("D011", "左氧氟沙星", "抗生素", "呼吸内科"),
    ("D012", "阿奇霉素", "抗生素", "呼吸内科"),
    ("D013", "氨溴索", "祛痰药", "呼吸内科"),
    ("D014", "布地奈德", "糖皮质激素", "呼吸内科"),
    # 消化内科用药
    ("D015", "奥美拉唑", "质子泵抑制剂", "消化内科"),
    ("D016", "铝碳酸镁", "抗酸药", "消化内科"),
    ("D017", "多潘立酮", "促胃肠动力", "消化内科"),
    # 内分泌科用药
    ("D018", "二甲双胍", "降糖药", "内分泌科"),
    ("D019", "格列齐特", "降糖药", "内分泌科"),
    ("D020", "吡格列酮", "降糖药", "内分泌科"),
]

# 危险社交圈1：心内科抗血小板组合（阿司匹林+氯吡格雷）- 高风险
DANGEROUS_CIRCLE_1 = {
    "name": "心内科抗血小板组合",
    "drugs": ["D001", "D002"],
    "departments": ["心内科"],
    "weight": 80,  # 高度共现
}

# 危险社交圈2：精神科药物跨科使用（奥氮平+利培酮）
DANGEROUS_CIRCLE_2 = {
    "name": "精神科药物跨科使用",
    "drugs": ["D007", "D008"],
    "departments": ["神经内科", "心内科", "肿瘤内科"],
    "weight": 60,
}

# 广泛联合用药：抗生素跨科广泛使用
WIDESPREAD_USE = {
    "drugs": ["D011", "D012"],
    "departments": DEPARTMENTS,  # 全科室广泛使用
    "weight": 50,
}


def generate_mock_drugs() -> List[Dict]:
    """生成20种常见药品数据"""
    drugs = []
    for drug_id, name, category, department in DRUGS_DATA:
        drugs.append(
            {
                "drug_id": drug_id,
                "name": name,
                "category": category,
                "department": department,
            }
        )
    return drugs


def generate_mock_orders(n_records: int = 1000, seed: int = 42) -> List[Dict]:
    """
    生成跨科室医嘱记录

    Args:
        n_records: 生成的记录数
        seed: 随机种子，确保可复现

    Returns:
        医嘱记录列表
    """
    random.seed(seed)

    orders = []
    base_date = datetime(2024, 1, 1)

    # 收集所有药品ID
    all_drug_ids = [d[0] for d in DRUGS_DATA]

    # 生成普通医嘱（随机分布）
    normal_count = int(n_records * 0.7)  # 70%普通记录

    for i in range(normal_count):
        patient_id = f"P{random.randint(1, 200):04d}"
        department = random.choice(DEPARTMENTS)
        drug_id = random.choice(all_drug_ids)
        timestamp = base_date + timedelta(
            days=random.randint(0, 365),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )

        orders.append(
            {
                "order_id": f"O{i + 1:05d}",
                "patient_id": patient_id,
                "department": department,
                "drug_id": drug_id,
                "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    # 生成危险社交圈1的共现记录（阿司匹林+氯吡格雷在心内科）
    circle1_count = int(n_records * 0.12)  # 12%来自危险圈1
    for i in range(circle1_count):
        patient_id = f"P{random.randint(1, 200):04d}"
        # 同一个患者同时使用两种药，在心内科
        timestamp = base_date + timedelta(
            days=random.randint(0, 365),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        # 两条记录，患者相同，时间相近
        orders.append(
            {
                "order_id": f"O{normal_count + i * 2 + 1:05d}",
                "patient_id": patient_id,
                "department": "心内科",
                "drug_id": "D001",  # 阿司匹林
                "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
        orders.append(
            {
                "order_id": f"O{normal_count + i * 2 + 2:05d}",
                "patient_id": patient_id,
                "department": "心内科",
                "drug_id": "D002",  # 氯吡格雷
                "timestamp": (
                    timestamp + timedelta(minutes=random.randint(1, 30))
                ).strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    # 生成危险社交圈2的跨科室共现记录（奥氮平+利培酮）
    circle2_count = int(n_records * 0.08)  # 8%来自危险圈2
    for i in range(circle2_count):
        patient_id = f"P{random.randint(1, 200):04d}"
        # 在多个科室轮转使用
        departments = random.sample(["神经内科", "心内科", "肿瘤内科"], 2)
        timestamp = base_date + timedelta(
            days=random.randint(0, 365),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        orders.append(
            {
                "order_id": f"O{normal_count + circle1_count * 2 + i * 2 + 1:05d}",
                "patient_id": patient_id,
                "department": departments[0],
                "drug_id": "D007",  # 奥氮平
                "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
        orders.append(
            {
                "order_id": f"O{normal_count + circle1_count * 2 + i * 2 + 2:05d}",
                "patient_id": patient_id,
                "department": departments[1],
                "drug_id": "D008",  # 利培酮
                "timestamp": (
                    timestamp + timedelta(minutes=random.randint(1, 60))
                ).strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    # 生成广泛联合用药记录（抗生素跨多科室）
    antibiotic_count = int(n_records * 0.1)  # 10%来自抗生素广泛使用
    for i in range(antibiotic_count):
        patient_id = f"P{random.randint(1, 200):04d}"
        department = random.choice(DEPARTMENTS)
        timestamp = base_date + timedelta(
            days=random.randint(0, 365),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        drug_id = random.choice(["D011", "D012"])  # 两种抗生素
        orders.append(
            {
                "order_id": f"O{normal_count + circle1_count * 2 + circle2_count * 2 + i + 1:05d}",
                "patient_id": patient_id,
                "department": department,
                "drug_id": drug_id,
                "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    # 裁剪到目标数量
    orders = orders[:n_records]

    # 按时间排序
    orders.sort(key=lambda x: x["timestamp"])

    # 重新编号
    for i, order in enumerate(orders):
        order["order_id"] = f"O{i + 1:05d}"

    return orders


def save_orders_to_csv(orders: List[Dict], output_path: str) -> None:
    """保存医嘱记录到CSV文件"""
    if not orders:
        raise ValueError("No orders to save")

    fieldnames = ["order_id", "patient_id", "department", "drug_id", "timestamp"]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(orders)


def get_drug_id_to_info() -> Dict[str, Dict]:
    """获取药品ID到药品信息的映射"""
    return {
        drug_id: {"name": name, "category": category, "department": dept}
        for drug_id, name, category, dept in DRUGS_DATA
    }


def main():
    """主函数：生成并保存模拟数据"""
    # 生成药品列表
    drugs = generate_mock_drugs()
    print(f"生成 {len(drugs)} 种药品")

    # 生成医嘱记录
    orders = generate_mock_orders(n_records=1000)
    print(f"生成 {len(orders)} 条医嘱记录")

    # 保存到CSV
    output_path = Path(__file__).parent.parent / "data" / "mock_orders.csv"
    save_orders_to_csv(orders, str(output_path))
    print(f"数据已保存到: {output_path}")

    # 打印统计信息
    drug_counts = {}
    dept_counts = {}
    for order in orders:
        drug_counts[order["drug_id"]] = drug_counts.get(order["drug_id"], 0) + 1
        dept_counts[order["department"]] = dept_counts.get(order["department"], 0) + 1

    print("\n=== 药品频次统计 ===")
    drug_info = get_drug_id_to_info()
    for drug_id, count in sorted(drug_counts.items(), key=lambda x: -x[1])[:10]:
        info = drug_info.get(drug_id, {})
        print(f"  {info.get('name', drug_id)} ({drug_id}): {count}次")

    print("\n=== 科室分布 ===")
    for dept, count in sorted(dept_counts.items(), key=lambda x: -x[1]):
        print(f"  {dept}: {count}条")


if __name__ == "__main__":
    main()
