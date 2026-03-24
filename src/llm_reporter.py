"""
LLM报告生成器模块
使用LLM将检测结果生成为可读的「药品社交报告」
"""

import os
import json
from typing import Dict, List, Optional, Any
from datetime import datetime

from .data_models import SocialCircle, Anomaly


class LLMReporter:
    """LLM报告生成器"""

    def __init__(
        self, api_key: Optional[str] = None, model_name: str = "gpt-3.5-turbo"
    ):
        """
        初始化LLM报告生成器

        Args:
            api_key: OpenAI API密钥，如果为None则使用mock模式
            model_name: 使用的模型名称
        """
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self._model_name = model_name
        self._use_mock = not self._api_key

    def _call_openai(self, prompt: str, max_tokens: int = 500) -> str:
        """
        调用OpenAI API

        Args:
            prompt: 提示词
            max_tokens: 最大token数

        Returns:
            API返回的文本
        """
        if self._use_mock:
            return self._generate_mock_response(prompt)

        try:
            import openai

            openai.api_key = self._api_key

            response = openai.chat.completions.create(
                model=self._model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一位医院药品监管专家，擅长用简洁专业的语言描述药品社交网络分析结果。",
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=max_tokens,
                temperature=0.7,
            )

            return response.choices[0].message.content.strip()

        except Exception:
            # API调用失败时降级到mock模式
            return self._generate_mock_response(prompt)

    def _generate_mock_response(self, prompt: str) -> str:
        """
        生成mock响应（当没有API密钥时使用）

        Args:
            prompt: 提示词

        Returns:
            模拟的响应文本
        """
        if "社交圈" in prompt or "社交网络" in prompt:
            return "【模拟报告】根据药品共现网络分析，该社交圈内的药品存在明显的联合用药特征，建议持续关注。"
        elif "异常" in prompt or "风险" in prompt:
            return "【模拟告警】检测到异常用药模式，建议药剂科重点审查。"
        elif "摘要" in prompt or "总览" in prompt:
            return (
                "【模拟摘要】本分析共发现N个药品社交圈，其中高风险圈M个，建议重点关注。"
            )
        else:
            return "【模拟响应】基于分析结果生成了这份报告。"

    def generate_social_circle_report(self, circle: SocialCircle) -> str:
        """
        为每个药品社交圈生成描述性报告

        Args:
            circle: SocialCircle对象

        Returns:
            社交圈的描述性报告文本
        """
        # 构建提示词
        drugs_info = []
        for drug in circle.drugs:
            drugs_info.append(
                f"- {drug.name}（{drug.category}，主供科室：{drug.department}）"
            )

        drugs_text = "\n".join(drugs_info)
        departments = ", ".join(circle.department_cluster)

        prompt = f"""请为以下药品社交圈生成一份简洁的分析报告：

【社交圈标签】{circle.label}
【风险评分】{circle.risk_score}/100
【涉及科室】{departments}
【圈内药品】
{drugs_text}

请用专业但易懂的语言描述：
1. 这个社交圈的典型用药特征
2. 可能存在的联合用药风险
3. 监管建议

请用中文输出，控制在200字以内。"""

        return self._call_openai(prompt, max_tokens=300)

    def generate_anomaly_alert(
        self, anomaly: Anomaly, drug_names: Optional[Dict[str, str]] = None
    ) -> str:
        """
        为异常检测结果生成告警文本

        Args:
            anomaly: Anomaly对象
            drug_names: 药品ID到名称的映射，用于展示更可读的药品名称

        Returns:
            告警文本
        """
        # 获取更可读的药品名称
        related_drugs_display = []
        for drug_id in anomaly.related_drugs[:5]:
            if drug_names and drug_id in drug_names:
                related_drugs_display.append(drug_names[drug_id])
            else:
                related_drugs_display.append(drug_id)

        drugs_text = "、".join(related_drugs_display)

        # 风险等级描述
        if anomaly.risk_score >= 70:
            risk_level = "高风险"
        elif anomaly.risk_score >= 40:
            risk_level = "中风险"
        else:
            risk_level = "低风险"

        # 异常类型描述
        type_descriptions = {
            "high_degree": "高度数异常（万能辅助用药）",
            "abnormal_clustering": "异常聚集模式",
            "cross_department": "跨科室异常共现",
        }
        type_desc = type_descriptions.get(anomaly.anomaly_type, anomaly.anomaly_type)

        prompt = f"""请为以下药品异常检测结果生成一条告警信息：

【异常ID】{anomaly.anomaly_id}
【异常类型】{type_desc}
【风险等级】{risk_level}（评分：{anomaly.risk_score}/100）
【涉及药品】{drugs_text}
【异常描述】{anomaly.description}

请生成一条简洁有力的告警信息，包含：
1. 异常性质的简要判断
2. 处置建议

请用中文输出，控制在100字以内，使用专业但易懂的语言。"""

        return self._call_openai(prompt, max_tokens=150)

    def generate_executive_summary(
        self,
        circles: List[SocialCircle],
        anomalies: List[Anomaly],
        network_stats: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        生成执行摘要

        Args:
            circles: SocialCircle列表
            anomalies: Anomaly列表
            network_stats: 网络统计信息（可选）

        Returns:
            执行摘要文本
        """
        # 统计信息
        total_circles = len(circles)
        high_risk_circles = sum(1 for c in circles if c.risk_score >= 70)
        medium_risk_circles = sum(1 for c in circles if 40 <= c.risk_score < 70)

        total_anomalies = len(anomalies)
        high_risk_anomalies = sum(1 for a in anomalies if a.risk_score >= 70)

        # 按类型统计异常
        anomaly_types: Dict[str, int] = {}
        for a in anomalies:
            anomaly_types[a.anomaly_type] = anomaly_types.get(a.anomaly_type, 0) + 1

        types_text = (
            "、".join([f"{k}（{v}个）" for k, v in anomaly_types.items()])
            if anomaly_types
            else "无"
        )

        network_info = ""
        if network_stats:
            network_info = f"""
【网络规模】{network_stats.get("node_count", "N")}个药品节点，{network_stats.get("edge_count", "N")}条共现关系
【网络密度】{network_stats.get("density", 0):.4f}
【平均度数】{network_stats.get("avg_degree", 0):.2f}"""

        prompt = f"""请为以下药品社交网络分析结果生成一份执行摘要：

【数据概览】
{network_info}

【社交圈分析】
- 总共发现 {total_circles} 个药品社交圈
- 高风险圈：{high_risk_circles} 个
- 中风险圈：{medium_risk_circles} 个

【异常检测】
- 总共发现 {total_anomalies} 个异常
- 高风险异常：{high_risk_anomalies} 个
- 异常类型分布：{types_text}

请生成一份简洁的执行摘要，包含：
1. 整体风险评估
2. 最需要关注的问题（1-2个）
3. 主要监管建议（2-3条）

请用中文输出，控制在300字以内，适合向科室负责人汇报。"""

        return self._call_openai(prompt, max_tokens=400)

    def format_cli_output(
        self,
        circles: List[SocialCircle],
        anomalies: List[Anomaly],
        network_stats: Optional[Dict[str, Any]] = None,
        show_details: bool = False,
    ) -> str:
        """
        格式化输出到CLI终端

        Args:
            circles: SocialCircle列表
            anomalies: Anomaly列表
            network_stats: 网络统计信息
            show_details: 是否显示详细信息

        Returns:
            格式化的CLI输出文本
        """
        lines = []
        lines.append("=" * 60)
        lines.append("        跨科室医嘱社交网络风险检测报告")
        lines.append("=" * 60)
        lines.append("")

        # 执行摘要
        total_circles = len(circles)
        high_risk_circles = sum(1 for c in circles if c.risk_score >= 70)
        total_anomalies = len(anomalies)
        high_risk_anomalies = sum(1 for a in anomalies if a.risk_score >= 70)

        lines.append("【整体概览】")
        lines.append(
            f"  • 发现 {total_circles} 个药品社交圈，其中 {high_risk_circles} 个高风险"
        )
        lines.append(
            f"  • 检测到 {total_anomalies} 个异常，其中 {high_risk_anomalies} 个高风险"
        )
        if network_stats:
            lines.append(
                f"  • 网络规模：{network_stats.get('node_count', 'N')}节点 / {network_stats.get('edge_count', 'N')}边"
            )
        lines.append("")

        # 高风险异常
        high_risk_anomaly_list = [a for a in anomalies if a.risk_score >= 70]
        if high_risk_anomaly_list:
            lines.append("【高风险异常】(风险评分≥70)")
            for i, anomaly in enumerate(high_risk_anomaly_list[:5], 1):
                risk_icon = "🔴" if anomaly.risk_score >= 85 else "🟠"
                lines.append(f"  {risk_icon} {anomaly.description[:60]}...")
            lines.append("")

        # 社交圈列表
        lines.append("【药品社交圈】")
        for i, circle in enumerate(circles[:5], 1):
            risk_icon = (
                "🔴"
                if circle.risk_score >= 70
                else ("🟠" if circle.risk_score >= 40 else "🟢")
            )
            drug_names = [d.name for d in circle.drugs[:3]]
            lines.append(
                f"  {i}. {risk_icon} {circle.label} (风险:{circle.risk_score:.0f})"
            )
            lines.append(f"     药品: {', '.join(drug_names)}...")
        lines.append("")

        # 显示LLM生成的摘要（如果有API密钥）
        if not self._use_mock:
            summary = self.generate_executive_summary(circles, anomalies, network_stats)
            lines.append("【LLM分析摘要】")
            lines.append(f"  {summary}")
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)

    def format_json_output(
        self,
        circles: List[SocialCircle],
        anomalies: List[Anomaly],
        network_stats: Optional[Dict[str, Any]] = None,
        include_llm_summary: bool = True,
    ) -> str:
        """
        格式化输出为JSON

        Args:
            circles: SocialCircle列表
            anomalies: Anomaly列表
            network_stats: 网络统计信息
            include_llm_summary: 是否包含LLM生成的摘要

        Returns:
            JSON格式的字符串
        """
        # 准备数据
        circles_data = []
        for circle in circles:
            circles_data.append(
                {
                    "circle_id": circle.circle_id,
                    "label": circle.label,
                    "risk_score": circle.risk_score,
                    "drugs": [
                        {
                            "drug_id": d.drug_id,
                            "name": d.name,
                            "category": d.category,
                            "department": d.department,
                        }
                        for d in circle.drugs
                    ],
                    "departments": list(circle.department_cluster),
                }
            )

        anomalies_data = []
        for anomaly in anomalies:
            anomalies_data.append(anomaly.to_dict())

        # 构建输出结构
        output = {
            "report_time": datetime.now().isoformat(),
            "network_stats": network_stats if network_stats else {},
            "summary": {
                "total_circles": len(circles),
                "high_risk_circles": sum(1 for c in circles if c.risk_score >= 70),
                "total_anomalies": len(anomalies),
                "high_risk_anomalies": sum(1 for a in anomalies if a.risk_score >= 70),
            },
            "social_circles": circles_data,
            "anomalies": anomalies_data,
        }

        # 添加LLM摘要
        if include_llm_summary and not self._use_mock:
            llm_summary = self.generate_executive_summary(
                circles, anomalies, network_stats
            )
            output["llm_summary"] = llm_summary

        return json.dumps(output, ensure_ascii=False, indent=2)

    def generate_full_report(
        self,
        circles: List[SocialCircle],
        anomalies: List[Anomaly],
        network_stats: Optional[Dict[str, Any]] = None,
        output_format: str = "text",
    ) -> str:
        """
        生成完整报告

        Args:
            circles: SocialCircle列表
            anomalies: Anomaly列表
            network_stats: 网络统计信息
            output_format: 输出格式 ("text" 或 "json")

        Returns:
            格式化后的完整报告
        """
        if output_format == "json":
            return self.format_json_output(circles, anomalies, network_stats)
        else:
            return self.format_cli_output(circles, anomalies, network_stats)
