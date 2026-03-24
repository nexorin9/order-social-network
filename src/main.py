"""
主入口文件
封装跨科室医嘱社交网络分析的完整流程，方便直接调用
"""

import os
from typing import Optional, List, Dict, Any

from .data_loader import DataLoader
from .graph_builder import DrugGraphBuilder
from .community_detector import CommunityDetector
from .anomaly_detector import AnomalyDetector
from .llm_reporter import LLMReporter
from .data_models import Drug, SocialCircle, Anomaly, NetworkStats
from .data_generator import DRUGS_DATA


class OrderSocialNetworkAnalyzer:
    """
    跨科室医嘱社交网络分析器

    封装完整分析流程：数据加载 → 网络构建 → 社区发现 → 异常检测 → 报告生成
    """

    def __init__(
        self, api_key: Optional[str] = None, min_weight: int = 1, skip_llm: bool = False
    ):
        """
        初始化分析器

        Args:
            api_key: OpenAI API密钥（可选，不提供则使用mock模式）
            min_weight: 最小共现次数阈值，低于此值的边将被忽略
            skip_llm: 是否跳过LLM调用
        """
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self._min_weight = min_weight
        self._skip_llm = skip_llm

        # 分析结果存储
        self._loader: Optional[DataLoader] = None
        self._graph_builder: Optional[DrugGraphBuilder] = None
        self._community_detector: Optional[CommunityDetector] = None
        self._anomaly_detector: Optional[AnomalyDetector] = None
        self._llm_reporter: Optional[LLMReporter] = None

        # 中间结果
        self._drug_info: Dict[str, Drug] = {}
        self._network: Any = None
        self._circles: List[SocialCircle] = []
        self._anomalies: List[Anomaly] = []
        self._network_stats: Optional[NetworkStats] = None
        self._analysis_completed: bool = False

    def _build_drug_info(self) -> Dict[str, Drug]:
        """构建药品ID到Drug对象的映射"""
        drug_info = {}
        for drug_id, name, category, department in DRUGS_DATA:
            drug_info[drug_id] = Drug(
                drug_id=drug_id, name=name, category=category, department=department
            )
        return drug_info

    def analyze_from_csv(
        self,
        csv_path: str,
        min_weight: Optional[int] = None,
        time_window_minutes: int = 60,
    ) -> "OrderSocialNetworkAnalyzer":
        """
        从CSV文件进行分析

        Args:
            csv_path: CSV文件路径
            min_weight: 最小共现次数阈值（覆盖初始化时的设置）
            time_window_minutes: 共现判定的时间窗口（分钟）

        Returns:
            self（支持链式调用）
        """
        if min_weight is None:
            min_weight = self._min_weight

        # 1. 加载数据
        self._loader = DataLoader.from_csv(csv_path)

        # 2. 构建药品信息映射
        self._drug_info = self._build_drug_info()

        # 3. 计算共现数据
        cooccurrence = self._loader.get_cooccurrence_count(
            same_patient=True, time_window_minutes=time_window_minutes
        )

        # 4. 构建药品共现网络
        self._graph_builder = DrugGraphBuilder()
        self._graph_builder.set_drug_info(self._drug_info)
        self._graph_builder.set_cooccurrence_data(cooccurrence)
        self._network = self._graph_builder.build_drug_drug_network(
            cooccurrence, min_weight=min_weight
        )
        self._network_stats = self._graph_builder.get_network_stats(self._network)

        # 5. 社区发现
        self._community_detector = CommunityDetector()
        self._community_detector.set_graph(self._network)
        self._community_detector.set_drug_info(self._drug_info)
        self._community_detector.detect_communities_louvain()
        self._circles = self._community_detector.label_communities()

        # 6. 异常检测
        self._anomaly_detector = AnomalyDetector()
        self._anomaly_detector.set_graph(self._network)
        self._anomaly_detector.set_drug_info(self._drug_info)
        self._anomalies = self._anomaly_detector.get_anomalies()

        # 标记分析完成
        self._analysis_completed = True

        return self

    def get_circles(self) -> List[SocialCircle]:
        """
        获取检测到的药品社交圈

        Returns:
            SocialCircle列表，按风险评分降序排列
        """
        if not self._analysis_completed:
            raise ValueError("分析尚未完成，请先调用 analyze_from_csv()")
        return self._circles

    def get_anomalies(self) -> List[Anomaly]:
        """
        获取检测到的异常

        Returns:
            Anomaly列表，按风险评分降序排列
        """
        if not self._analysis_completed:
            raise ValueError("分析尚未完成，请先调用 analyze_from_csv()")
        return self._anomalies

    def get_network_stats(self) -> Optional[NetworkStats]:
        """
        获取网络统计信息

        Returns:
            NetworkStats对象
        """
        if not self._analysis_completed:
            raise ValueError("分析尚未完成，请先调用 analyze_from_csv()")
        return self._network_stats

    def get_high_risk_circles(self, threshold: float = 70.0) -> List[SocialCircle]:
        """
        获取高风险社交圈

        Args:
            threshold: 风险评分阈值

        Returns:
            高风险社交圈列表
        """
        return [c for c in self.get_circles() if c.risk_score >= threshold]

    def get_high_risk_anomalies(self, threshold: float = 70.0) -> List[Anomaly]:
        """
        获取高风险异常

        Args:
            threshold: 风险评分阈值

        Returns:
            高风险异常列表
        """
        return [a for a in self.get_anomalies() if a.risk_score >= threshold]

    def generate_report(
        self, output_format: str = "text", include_llm_summary: bool = True
    ) -> str:
        """
        生成完整分析报告

        Args:
            output_format: 输出格式 ("text" 或 "json")
            include_llm_summary: 是否包含LLM生成的摘要（仅text格式有效）

        Returns:
            格式化后的报告文本
        """
        if not self._analysis_completed:
            raise ValueError("分析尚未完成，请先调用 analyze_from_csv()")

        # 创建LLM报告生成器
        if self._skip_llm:
            api_key = None
        else:
            api_key = self._api_key

        self._llm_reporter = LLMReporter(api_key=api_key)

        # 获取网络统计的字典形式
        network_stats_dict = (
            self._network_stats.to_dict() if self._network_stats else None
        )

        # 生成报告
        return self._llm_reporter.generate_full_report(
            circles=self._circles,
            anomalies=self._anomalies,
            network_stats=network_stats_dict,
            output_format=output_format,
        )

    def save_graph(self, output_path: str, format: str = "graphml") -> None:
        """
        保存药品共现网络到文件

        Args:
            output_path: 输出文件路径
            format: 格式类型（"graphml", "gexf", "gml"）
        """
        if not self._analysis_completed:
            raise ValueError("分析尚未完成，请先调用 analyze_from_csv()")

        self._graph_builder.save_graph(self._network, output_path, format)

    def get_drug_info(self) -> Dict[str, Drug]:
        """
        获取药品信息映射

        Returns:
            {drug_id: Drug对象} 的字典
        """
        return self._drug_info

    def get_network(self):
        """
        获取药品共现网络图

        Returns:
            NetworkX图对象
        """
        return self._network


def main():
    """命令行入口函数"""
    import argparse

    parser = argparse.ArgumentParser(
        prog="order-social-network-analyzer", description="跨科室医嘱社交网络分析器"
    )

    parser.add_argument(
        "--input", "-i", required=True, help="输入CSV文件路径（医嘱数据）"
    )

    parser.add_argument("--output", "-o", help="输出报告文件路径（可选）")

    parser.add_argument(
        "--format",
        "-f",
        choices=["text", "json"],
        default="text",
        help="输出格式，默认 text",
    )

    parser.add_argument("--skip-llm", action="store_true", help="跳过LLM调用")

    parser.add_argument("--min-weight", type=int, default=1, help="最小共现次数阈值")

    args = parser.parse_args()

    # 创建分析器并执行分析
    analyzer = OrderSocialNetworkAnalyzer(
        skip_llm=args.skip_llm, min_weight=args.min_weight
    )

    analyzer.analyze_from_csv(args.input)

    # 生成报告
    report = analyzer.generate_report(output_format=args.format)

    # 输出
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"报告已保存到: {args.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
