"""
命令行交互界面模块
支持加载数据、构建网络、执行社区发现、生成报告等完整流程
"""

import argparse
import sys
import os
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.panel import Panel
from rich import box

# 添加src目录到路径以便导入
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_loader import DataLoader
from src.graph_builder import DrugGraphBuilder
from src.community_detector import CommunityDetector
from src.anomaly_detector import AnomalyDetector
from src.llm_reporter import LLMReporter
from src.visualizer import NetworkVisualizer
from src.data_models import Drug
from src.data_generator import DRUGS_DATA


__version__ = "0.1.0"
console = Console()


def build_drug_info() -> dict:
    """构建药品ID到Drug对象的映射"""
    drug_info = {}
    for drug_id, name, category, department in DRUGS_DATA:
        drug_info[drug_id] = Drug(
            drug_id=drug_id, name=name, category=category, department=department
        )
    return drug_info


def run_analysis(
    input_path: str,
    output_path: Optional[str] = None,
    output_format: str = "text",
    skip_llm: bool = False,
    min_weight: int = 1,
    verbose: bool = False,
    visualize: bool = False,
    export_gexf: Optional[str] = None,
) -> int:
    """
    运行完整分析流程

    Args:
        input_path: 输入CSV文件路径
        output_path: 输出报告文件路径（可选）
        output_format: 输出格式 ("text" 或 "json")
        skip_llm: 是否跳过LLM调用
        min_weight: 最小共现次数阈值
        verbose: 是否输出详细日志

    Returns:
        0 表示成功，非0表示失败
    """
    try:
        steps = [
            "加载医嘱数据",
            "构建药品映射",
            "计算共现关系",
            "构建共现网络",
            "执行社区发现",
            "生成社交圈标签",
            "检测异常模式",
            "生成分析报告",
        ]

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            main_task = progress.add_task(
                "[cyan]药品社交网络分析进度", total=len(steps)
            )

            # 1. 加载数据
            progress.update(main_task, description=f"[cyan]{steps[0]}...")
            loader = DataLoader.from_csv(input_path)
            orders = loader.orders
            if verbose:
                console.print(f"[dim][INFO] 加载了 {len(orders)} 条医嘱记录[/dim]")
            progress.advance(main_task)

            # 2. 构建药品信息映射
            progress.update(main_task, description=f"[cyan]{steps[1]}...")
            drug_info = build_drug_info()
            if verbose:
                console.print(f"[dim][INFO] 加载了 {len(drug_info)} 种药品信息[/dim]")
            progress.advance(main_task)

            # 3. 计算共现数据
            progress.update(main_task, description=f"[cyan]{steps[2]}...")
            cooccurrence = loader.get_cooccurrence_count(
                same_patient=True, time_window_minutes=60
            )
            if verbose:
                console.print(f"[dim][INFO] 发现 {len(cooccurrence)} 对药品共现[/dim]")
            progress.advance(main_task)

            # 4. 构建药品共现网络
            progress.update(main_task, description=f"[cyan]{steps[3]}...")
            graph_builder = DrugGraphBuilder()
            graph_builder.set_drug_info(drug_info)
            graph_builder.set_cooccurrence_data(cooccurrence)
            network = graph_builder.build_drug_drug_network(
                cooccurrence, min_weight=min_weight
            )
            stats = graph_builder.get_network_stats(network)
            if verbose:
                console.print(
                    f"[dim][INFO] 网络: {stats.node_count} 节点, {stats.edge_count} 边, 密度 {stats.density:.4f}[/dim]"
                )
            progress.advance(main_task)

            # 5. 社区发现
            progress.update(main_task, description=f"[cyan]{steps[4]}...")
            community_detector = CommunityDetector()
            community_detector.set_graph(network)
            community_detector.set_drug_info(drug_info)
            communities = community_detector.detect_communities_louvain()
            if verbose:
                console.print(f"[dim][INFO] 发现 {len(communities)} 个药品社交圈[/dim]")
            progress.advance(main_task)

            # 6. 为社区生成标签
            progress.update(main_task, description=f"[cyan]{steps[5]}...")
            social_circles = community_detector.label_communities()

            # 可视化输出
            if visualize:
                visualizer = NetworkVisualizer()
                visualizer.set_graph(network)
                visualizer.set_drug_info(drug_info)
                visualizer.set_communities(communities, community_detector._partition)
                ascii_graph = visualizer.ascii_network()
                console.print()
                console.print(
                    Panel(
                        f"[bold green]网络拓扑可视化[/bold green]\n[dim]{ascii_graph}[/dim]",
                        box=box.DOUBLE,
                    )
                )
                topology_summary = visualizer.get_topology_summary()
                console.print(f"[dim]拓扑摘要: {topology_summary}[/dim]")

            # 导出GEXF
            if export_gexf:
                visualizer_exp = NetworkVisualizer()
                visualizer_exp.set_graph(network)
                visualizer_exp.set_drug_info(drug_info)
                if communities and community_detector._partition:
                    visualizer_exp.set_communities(
                        communities, community_detector._partition
                    )
                    gexf_path = visualizer_exp.export_gexf_with_communities(export_gexf)
                else:
                    gexf_path = visualizer_exp.export_gexf(export_gexf)
                console.print(f"[green]✓[/green] GEXF文件已导出: {gexf_path}")

            progress.advance(main_task)

            # 7. 异常检测
            progress.update(main_task, description=f"[cyan]{steps[6]}...")
            anomaly_detector = AnomalyDetector()
            anomaly_detector.set_graph(network)
            anomaly_detector.set_drug_info(drug_info)
            anomaly_detector.get_anomaly_report()
            anomalies = anomaly_detector.get_anomalies()
            progress.advance(main_task)

            # 8. 生成报告
            progress.update(main_task, description=f"[cyan]{steps[7]}...")
            network_stats = graph_builder.get_network_stats(network).to_dict()
            drug_names = {drug_id: drug.name for drug_id, drug in drug_info.items()}
            api_key = os.environ.get("OPENAI_API_KEY", "") if not skip_llm else None
            llm_reporter = LLMReporter(api_key=api_key)
            report = llm_reporter.generate_full_report(
                circles=social_circles,
                anomalies=anomalies,
                network_stats=network_stats,
                output_format=output_format,
            )
            progress.advance(main_task)

        # 输出报告
        if output_format == "text":
            # 使用rich表格展示结果
            _print_rich_output(
                social_circles, anomalies, network_stats, llm_reporter, drug_names
            )
        elif output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(report)
            console.print(f"[green]✓[/green] 报告已保存到: {output_path}")
        else:
            console.print(report)

        return 0

    except FileNotFoundError as e:
        console.print(f"[red]✗[/red] [bold]文件未找到:[/bold] {e}")
        return 1
    except Exception as e:
        console.print(f"[red]✗[/red] [bold]分析过程中发生错误:[/bold] {e}")
        if verbose:
            import traceback

            traceback.print_exc()
        return 1


def _get_risk_style(risk_score: float) -> tuple:
    """根据风险评分返回rich颜色和图标"""
    if risk_score >= 70:
        return "red", "●", "高风险"
    elif risk_score >= 40:
        return "yellow", "●", "中风险"
    else:
        return "green", "●", "低风险"


def _print_rich_output(
    social_circles, anomalies, network_stats, llm_reporter, drug_names
):
    """使用rich库打印格式化的输出"""
    console.print()
    console.print(
        Panel("[bold cyan]跨科室医嘱社交网络风险检测报告[/bold cyan]", box=box.DOUBLE)
    )
    console.print()

    # 概览统计
    total_circles = len(social_circles)
    high_risk_circles = sum(1 for c in social_circles if c.risk_score >= 70)
    total_anomalies = len(anomalies)
    high_risk_anomalies = sum(1 for a in anomalies if a.risk_score >= 70)

    overview_table = Table(box=box.SIMPLE, show_header=False)
    overview_table.add_column("指标", style="cyan")
    overview_table.add_column("数值", style="white")
    overview_table.add_row("药品社交圈总数", str(total_circles))
    overview_table.add_row(
        "高风险社交圈", f"[red]{high_risk_circles}[/red]" if high_risk_circles else "0"
    )
    overview_table.add_row("检测到异常总数", str(total_anomalies))
    overview_table.add_row(
        "高风险异常",
        f"[red]{high_risk_anomalies}[/red]" if high_risk_anomalies else "0",
    )
    if network_stats:
        overview_table.add_row("网络节点数", str(network_stats.get("node_count", "N")))
        overview_table.add_row("网络边数", str(network_stats.get("edge_count", "N")))
    console.print(Panel(overview_table, title="[bold]整体概览[/bold]"))

    # 高风险异常表格
    console.print()
    if anomalies:
        anomaly_table = Table(
            title="[bold]异常告警[/bold]",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold red",
        )
        anomaly_table.add_column("风险", justify="center", style="bold")
        anomaly_table.add_column("类型", style="cyan")
        anomaly_table.add_column("描述", style="white")
        anomaly_table.add_column("评分", justify="right", style="bold")

        sorted_anomalies = sorted(anomalies, key=lambda x: x.risk_score, reverse=True)[
            :10
        ]
        for anomaly in sorted_anomalies:
            color, icon, level = _get_risk_style(anomaly.risk_score)
            type_map = {
                "high_degree": "高度数",
                "abnormal_clustering": "异常聚集",
                "cross_department": "跨科室",
            }
            type_str = type_map.get(anomaly.anomaly_type, anomaly.anomaly_type)
            anomaly_table.add_row(
                f"[{color}]{icon}[/{color}]",
                f"[{color}]{type_str}[/{color}]",
                anomaly.description[:40] + "..."
                if len(anomaly.description) > 40
                else anomaly.description,
                f"[{color}]{anomaly.risk_score:.0f}[/{color}]",
            )
        console.print(anomaly_table)

    # 社交圈表格
    console.print()
    if social_circles:
        circle_table = Table(
            title="[bold]药品社交圈[/bold]",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold cyan",
        )
        circle_table.add_column("风险", justify="center", style="bold")
        circle_table.add_column("社交圈", style="cyan")
        circle_table.add_column("主要药品", style="white")
        circle_table.add_column("评分", justify="right", style="bold")

        sorted_circles = sorted(
            social_circles, key=lambda x: x.risk_score, reverse=True
        )
        for circle in sorted_circles[:10]:
            color, icon, level = _get_risk_style(circle.risk_score)
            drug_names_list = [d.name for d in circle.drugs[:3]]
            drugs_str = ", ".join(drug_names_list)
            circle_table.add_row(
                f"[{color}]{icon}[/{color}]",
                circle.label,
                drugs_str + "..."
                if len(", ".join([d.name for d in circle.drugs])) > len(drugs_str) + 3
                else drugs_str,
                f"[{color}]{circle.risk_score:.0f}[/{color}]",
            )
        console.print(circle_table)

    console.print()
    console.print(
        Panel(
            "[dim]分析完成 - 如需详细报告，请使用 --output 参数导出[/dim]",
            box=box.SIMPLE,
        )
    )


def main():
    """CLI主入口函数"""
    parser = argparse.ArgumentParser(
        prog="order-social-network",
        description="跨科室医嘱社交网络风险检测器 - 构建药品跨科室共现网络，用社区发现算法识别「药品社交圈」，检测异常聚集模式",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s --input data/mock_orders.csv
  %(prog)s --input data/mock_orders.csv --format json --output report.json
  %(prog)s --input data/mock_orders.csv --skip-llm
  %(prog)s --input data/mock_orders.csv --min-weight 2 -v
  %(prog)s --input data/mock_orders.csv --visualize
  %(prog)s --input data/mock_orders.csv --export-gexf output/network.gexf
  %(prog)s --input data/mock_orders.csv --visualize --export-gexf output/network.gexf
        """,
    )

    # 添加参数
    parser.add_argument(
        "--input", "-i", required=True, help="输入CSV文件路径（医嘱数据）"
    )

    parser.add_argument(
        "--output", "-o", help="输出报告文件路径（可选，默认输出到终端）"
    )

    parser.add_argument(
        "--format",
        "-f",
        choices=["text", "json"],
        default="text",
        help="输出格式：text（文本格式）或 json（JSON格式），默认 text",
    )

    parser.add_argument(
        "--skip-llm", action="store_true", help="跳过LLM调用，仅进行图分析和异常检测"
    )

    parser.add_argument(
        "--min-weight",
        type=int,
        default=1,
        help="最小共现次数阈值，低于此值的边将被忽略，默认 1",
    )

    parser.add_argument("--verbose", "-v", action="store_true", help="输出详细日志信息")

    parser.add_argument(
        "--version", "-V", action="version", version=f"%(prog)s {__version__}"
    )

    parser.add_argument(
        "--visualize", action="store_true", help="输出ASCII艺术风格的网络拓扑可视化图"
    )

    parser.add_argument(
        "--export-gexf", metavar="PATH", help="导出网络图为GEXF格式（供Gephi使用）"
    )

    args = parser.parse_args()

    # 检查输入文件是否存在
    if not os.path.exists(args.input):
        console.print(f"[red]✗[/red] [bold]输入文件不存在:[/bold] {args.input}")
        sys.exit(1)

    # 运行分析
    exit_code = run_analysis(
        input_path=args.input,
        output_path=args.output,
        output_format=args.format,
        skip_llm=args.skip_llm,
        min_weight=args.min_weight,
        verbose=args.verbose,
        visualize=args.visualize,
        export_gexf=args.export_gexf,
    )

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
