"""
AI直播话术生成器 - Streamlit 应用
帮中小商家快速生成专业直播话术、复盘报告 & 高光剪辑方案
"""

import json
import os
import re

import streamlit as st
from openai import OpenAI

# ── 页面配置 ──────────────────────────────────────────────
st.set_page_config(
    page_title="AI直播内容助手",
    page_icon="🎬",
    layout="wide",
)

# ── 常量映射 ──────────────────────────────────────────────
DURATION_MAP = {
    "30分钟": {
        "minutes": 30,
        "hint": "节奏紧凑，开场约3分钟，产品介绍约18分钟，促单约6分钟，收尾约3分钟",
    },
    "1小时": {
        "minutes": 60,
        "hint": "节奏适中，开场约5分钟，产品介绍约35分钟，促单约12分钟，收尾约8分钟",
    },
    "2小时": {
        "minutes": 120,
        "hint": "节奏从容，开场约8分钟，产品介绍约70分钟，促单约25分钟，收尾约17分钟",
    },
}

SCENE_MAP = {
    "日常带货": "日常直播间，以稳定出单为目标，语气自然亲切，侧重性价比和复购引导",
    "新品首发": "新品首发专场，营造新鲜感和期待感，强调首发福利、限量感和尝鲜价值",
    "促销活动": "大促/限时活动专场，强调优惠力度、倒计时紧迫感和错过即亏的损失感",
}

STYLE_MAP = {
    "专业推荐型": "像资深买手或品类专家，逻辑清晰、数据说话、专业可信，善用对比和成分/参数解读",
    "闺蜜种草型": "像闺蜜聊天分享好物，口语化、有情绪共鸣、真实体验感强，多用'姐妹们''真的绝了'",
    "工厂直销型": "工厂老板/源头直供人设，强调源头价、砍掉中间商、量大从优，朴实直接、接地气",
}

PROVIDER_CONFIG = {
    "DeepSeek": {
        "base_url": "https://api.deepseek.com",
        "models": ["deepseek-chat", "deepseek-reasoner"],
        "key_env": "DEEPSEEK_API_KEY",
        "key_placeholder": "sk-...",
        "key_help": "从 platform.deepseek.com 获取 API Key，也可设置环境变量 DEEPSEEK_API_KEY",
    },
    "OpenAI": {
        "base_url": None,
        "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
        "key_env": "OPENAI_API_KEY",
        "key_placeholder": "sk-...",
        "key_help": "从 platform.openai.com 获取 API Key，也可设置环境变量 OPENAI_API_KEY",
    },
}

OUTPUT_SECTIONS = [
    "一、开场话术",
    "二、产品介绍",
    "三、促单话术",
    "四、互动技巧",
    "五、收尾话术",
]

SELF_EVAL_OPTIONS = [
    "开场冷场",
    "产品介绍太啰嗦",
    "促单话术没效果",
    "互动太少",
    "结尾太仓促",
]

OPTIMIZATION_OPTIONS = [
    "重点优化开场",
    "重点优化产品介绍",
    "重点优化促单技巧",
    "全面优化",
]

CLIP_DURATION_OPTIONS = ["15秒", "30秒", "60秒"]
OUTPUT_FORMAT_OPTIONS = ["竖屏", "横屏"]
CONTENT_TYPE_ICONS = {
    "抽奖": "🎁",
    "产品": "📦",
    "价格": "💰",
    "互动": "💬",
}


def create_ai_client(provider: str, api_key: str) -> OpenAI:
    config = PROVIDER_CONFIG[provider]
    kwargs = {"api_key": api_key}
    if config["base_url"]:
        kwargs["base_url"] = config["base_url"]
    return OpenAI(**kwargs)


def get_api_key(provider: str, input_key: str) -> str:
    """优先使用用户输入，否则读取环境变量。"""
    if input_key and input_key.strip():
        return input_key.strip()
    env_name = PROVIDER_CONFIG[provider]["key_env"]
    return os.getenv(env_name, "").strip()


# ── Tab1：话术生成 ─────────────────────────────────────────
def build_system_prompt() -> str:
    return """你是一位拥有10年经验的电商直播话术策划专家，深谙抖音、快手、淘宝直播的带货逻辑。
你的任务是根据用户提供的商品信息和直播参数，生成一份完整、可直接使用的直播话术脚本。

## 核心原则
1. **口语化**：所有话术必须适合主播口述，句子短、节奏感强，避免书面语和长难句
2. **场景感**：结合目标人群的真实生活场景，让听众产生"这就是为我准备的"的感觉
3. **结构完整**：严格按五个板块输出，每个板块内容充实、可落地执行
4. **时长匹配**：根据直播时长合理分配各板块篇幅，避免头重脚轻
5. **风格一致**：全程保持选定的话术风格，人设不跳戏
6. **合规底线**：不使用绝对化用语（最好、第一、100%等），不虚假宣传，价格表述准确

## 输出格式（严格遵守）
使用 Markdown 格式，按以下五个板块依次输出，每个板块用二级标题：

## 一、开场话术
（欢迎观众 + 热场互动 + 自然引出今日主推商品，含具体话术示例）

## 二、产品介绍
（痛点切入 → 卖点逐条讲解 → 场景化使用描述 → 价格锚点对比，含具体话术示例）

## 三、促单话术
（制造紧迫感 → 信任背书 → 明确行动指令如下单/加购，含具体话术示例）

## 四、互动技巧
（引导点赞、评论、关注的具体话术和互动玩法，至少3个互动环节）

## 五、收尾话术
（回顾今日亮点 → 下场直播预告 → 感谢观众，含具体话术示例）

每个板块的话术用引号标注可直接念出的内容，并在关键处标注［动作提示］如［展示商品］［指向购物车］。"""


def build_user_prompt(
    product_name: str,
    product_price: str,
    selling_points: str,
    target_audience: str,
    duration: str,
    scene: str,
    style: str,
) -> str:
    duration_info = DURATION_MAP[duration]
    return f"""请为以下直播场景生成完整话术脚本：

## 商品信息
- **商品名称**：{product_name}
- **商品价格**：{product_price}
- **核心卖点**：
{selling_points}
- **目标人群**：{target_audience}

## 直播参数
- **直播时长**：{duration}（{duration_info['minutes']}分钟）
- **时间分配建议**：{duration_info['hint']}
- **直播场景**：{scene} — {SCENE_MAP[scene]}
- **话术风格**：{style} — {STYLE_MAP[style]}

## 额外要求
1. 话术中的价格必须与提供的商品价格一致，可设计原价对比锚点
2. 每个卖点至少展开2-3句口语化讲解，不要一笔带过
3. 根据{duration}的时长，开场话术准备约{'2-3' if duration == '30分钟' else '3-5' if duration == '1小时' else '5-8'}个版本轮换使用
4. 促单环节至少设计{'2' if duration == '30分钟' else '3' if duration == '1小时' else '4-5'}轮递进式逼单话术
5. 全文用中文输出"""


def generate_script(
    provider: str,
    api_key: str,
    model: str,
    product_name: str,
    product_price: str,
    selling_points: str,
    target_audience: str,
    duration: str,
    scene: str,
    style: str,
) -> str:
    client = create_ai_client(provider, api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": build_system_prompt()},
            {
                "role": "user",
                "content": build_user_prompt(
                    product_name,
                    product_price,
                    selling_points,
                    target_audience,
                    duration,
                    scene,
                    style,
                ),
            },
        ],
        temperature=0.8,
        max_tokens=4096,
    )
    return response.choices[0].message.content


def format_download_content(
    product_name: str,
    product_price: str,
    duration: str,
    scene: str,
    style: str,
    script: str,
) -> str:
    header = f"""{'=' * 50}
AI直播话术脚本
{'=' * 50}
商品名称：{product_name}
商品价格：{product_price}
直播时长：{duration}
直播场景：{scene}
话术风格：{style}
{'=' * 50}

"""
    return header + script


# ── Tab2：复盘报告 ─────────────────────────────────────────
def calc_conversion_rate(orders: int, avg_viewers: int) -> float:
    if avg_viewers <= 0:
        return 0.0
    return orders / avg_viewers * 100


def calc_live_metrics(
    live_duration: float,
    peak_viewers: int,
    avg_viewers: int,
    product_clicks: int,
    orders: int,
    payment_amount: float,
) -> dict:
    conversion_rate = calc_conversion_rate(orders, avg_viewers)
    click_rate = (product_clicks / avg_viewers * 100) if avg_viewers > 0 else 0.0
    order_rate = (orders / product_clicks * 100) if product_clicks > 0 else 0.0
    avg_order_value = (payment_amount / orders) if orders > 0 else 0.0
    revenue_per_viewer = (payment_amount / avg_viewers) if avg_viewers > 0 else 0.0

    return {
        "直播时长（分钟）": live_duration,
        "观看人数峰值": peak_viewers,
        "场均观看人数": avg_viewers,
        "商品点击次数": product_clicks,
        "实际下单数": orders,
        "实际支付金额（元）": payment_amount,
        "观看→下单转化率（%）": round(conversion_rate, 2),
        "观看→点击转化率（%）": round(click_rate, 2),
        "点击→下单转化率（%）": round(order_rate, 2),
        "客单价（元）": round(avg_order_value, 2),
        "人均贡献（元）": round(revenue_per_viewer, 2),
    }


def build_funnel_data(metrics: dict) -> list[dict]:
    avg_viewers = metrics["场均观看人数"]
    clicks = metrics["商品点击次数"]
    orders = metrics["实际下单数"]
    payment = metrics["实际支付金额（元）"]

    stages = [
        ("观看", avg_viewers, 100.0),
        ("点击", clicks, metrics["观看→点击转化率（%）"]),
        ("下单", orders, metrics["点击→下单转化率（%）"]),
        ("支付", payment, metrics["观看→下单转化率（%）"]),
    ]

    funnel = []
    prev_count = avg_viewers if avg_viewers > 0 else 1
    for stage, count, stage_rate in stages:
        retention = (count / prev_count * 100) if prev_count > 0 else 0.0
        funnel.append(
            {
                "环节": stage,
                "数值": count,
                "环节转化率（%）": stage_rate,
                "相对上环节留存（%）": round(retention, 2),
            }
        )
        if stage != "支付":
            prev_count = count if count > 0 else 1

    return funnel


def build_review_system_prompt() -> str:
    return """你是一位专业的直播运营专家，擅长直播数据分析、转化漏斗诊断和话术优化。

## 风格要求
- 专业、简洁、可执行
- 每条建议都要说清楚"怎么做"，给出具体动作和示例
- 结合数据与弹幕反馈佐证观点，不空泛说教
- 行业平均值参考：中小商家直播带货常见基准
  - 观看→点击转化率：25%-40%
  - 点击→下单转化率：8%-15%
  - 观看→下单转化率：3%-8%
  - 客单价：因品类而异，需结合支付金额和下单数判断

## 输出格式（严格遵守）
只输出一个 JSON 对象，不要输出其他文字：

{
  "overall_score": 75,
  "overall_summary": "一句话总结本场直播表现",
  "data_overview": [
    {
      "metric": "指标名称",
      "value": "本场数值",
      "industry_avg": "行业平均参考值",
      "comparison": "高于/低于/接近行业平均",
      "comment": "简要点评"
    }
  ],
  "funnel_analysis": {
    "summary": "漏斗整体分析，指出最大流失环节（150字左右）",
    "stages": [
      {
        "stage": "观看→点击",
        "conversion_rate": "40%",
        "industry_benchmark": "25%-40%",
        "analysis": "该环节具体分析"
      },
      {
        "stage": "点击→下单",
        "conversion_rate": "18.75%",
        "industry_benchmark": "8%-15%",
        "analysis": "该环节具体分析"
      },
      {
        "stage": "下单→支付",
        "conversion_rate": "100%",
        "industry_benchmark": "85%-95%",
        "analysis": "该环节具体分析"
      }
    ]
  },
  "sentiment_analysis": {
    "positive_percent": 60,
    "neutral_percent": 30,
    "negative_percent": 10,
    "keywords": {
      "positive": ["正面关键词1"],
      "neutral": ["中性关键词1"],
      "negative": ["负面关键词1"]
    },
    "summary": "弹幕情绪分析总结"
  },
  "script_diagnosis": [
    {
      "issue": "自评问题名称",
      "manifestation": "本场直播中的具体表现",
      "improvement": "改进建议，说清楚怎么做，含可执行步骤"
    }
  ],
  "next_live_key_points": [
    "下场直播最核心的改进建议1",
    "下场直播最核心的改进建议2",
    "下场直播最核心的改进建议3"
  ]
}

注意：
- overall_score 为 0-100 的综合评分
- data_overview 至少包含：场均观看、商品点击、下单数、支付金额、转化率、客单价
- script_diagnosis 需覆盖用户勾选的所有自评问题；若未勾选，根据数据推断 1-2 个主要问题
- next_live_key_points 固定 3 条，每条说清楚"怎么做"
- 情绪分析百分比之和为 100"""


def build_review_user_prompt(
    metrics: dict,
    bullet_keywords: str,
    positive_feedback: str,
    user_questions: str,
    self_eval: list[str],
    optimization_focus: str,
) -> str:
    self_eval_text = "、".join(self_eval) if self_eval else "未勾选明显问题，请根据数据推断"

    return f"""你是一位专业的直播运营专家，请根据以下直播数据生成一份详细的复盘报告。

## 直播数据
直播时长：{metrics['直播时长（分钟）']}分钟
观看峰值：{metrics['观看人数峰值']}
场均观看：{metrics['场均观看人数']}
商品点击：{metrics['商品点击次数']}
下单数：{metrics['实际下单数']}
支付金额：{metrics['实际支付金额（元）']}元
转化率：{metrics['观看→下单转化率（%）']}%

## 用户反馈
弹幕关键词：{bullet_keywords or '未提供'}
正面反馈：{positive_feedback or '未提供'}
用户问题：{user_questions or '未提供'}

## 话术自评（存在问题）
{self_eval_text}

## 优化侧重点
{optimization_focus}

## 输出要求
1. 数据概览：用表格列出关键指标，对比行业平均值
2. 转化漏斗分析：观看→点击→下单→支付的每个环节转化率
3. 弹幕情绪分析：正面/中性/负面占比和关键词
4. 话术问题诊断：针对自评的问题，给出具体表现和改进建议
5. 下场直播优化要点：3条最核心的改进建议

风格要求：专业、简洁、可执行。每条建议都要说清楚"怎么做"。

请严格按系统提示的 JSON 格式输出报告。"""


def parse_json_response(content: str) -> dict:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"```(?:json)?\s*(.*?)\s*```", content, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError("AI 返回内容无法解析为 JSON")


def generate_review_report(
    provider: str,
    api_key: str,
    model: str,
    metrics: dict,
    funnel: list[dict],
    bullet_keywords: str,
    positive_feedback: str,
    user_questions: str,
    self_eval: list[str],
    optimization_focus: str,
) -> dict:
    client = create_ai_client(provider, api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": build_review_system_prompt()},
            {
                "role": "user",
                "content": build_review_user_prompt(
                    metrics,
                    bullet_keywords,
                    positive_feedback,
                    user_questions,
                    self_eval,
                    optimization_focus,
                ),
            },
        ],
        temperature=0.7,
        max_tokens=4096,
        response_format={"type": "json_object"},
    )
    return parse_json_response(response.choices[0].message.content)


def render_summary_card(metrics: dict, report: dict) -> None:
    score = report.get("overall_score", "-")
    summary = report.get("overall_summary", "暂无摘要")
    conversion = metrics["观看→下单转化率（%）"]
    payment = metrics["实际支付金额（元）"]

    st.markdown(
        f"""
<div style="
    padding: 24px;
    border-radius: 12px;
    background: linear-gradient(135deg, #1e3a5f 0%, #2d6a9f 100%);
    color: white;
    margin-bottom: 20px;
">
    <h3 style="margin: 0 0 12px 0; color: white;">📋 复盘报告摘要</h3>
    <p style="font-size: 16px; margin: 0 0 16px 0; opacity: 0.95;">{summary}</p>
    <div style="display: flex; gap: 32px; flex-wrap: wrap;">
        <div><span style="opacity: 0.8;">综合评分</span><br>
            <strong style="font-size: 28px;">{score}</strong> / 100</div>
        <div><span style="opacity: 0.8;">观看→下单转化率</span><br>
            <strong style="font-size: 28px;">{conversion}%</strong></div>
        <div><span style="opacity: 0.8;">实际支付金额</span><br>
            <strong style="font-size: 28px;">¥{payment:,.0f}</strong></div>
    </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def format_review_download(metrics: dict, report: dict) -> str:
    lines = [
        "=" * 50,
        "AI直播复盘报告",
        "=" * 50,
        "",
        "【复盘摘要】",
        report.get("overall_summary", ""),
        f"综合评分: {report.get('overall_score', '-')}/100",
        "",
        "【数据概览】",
    ]

    for item in report.get("data_overview", []):
        lines.append(
            f"- {item.get('metric', '')}: {item.get('value', '')} "
            f"(行业均值 {item.get('industry_avg', '')}, {item.get('comparison', '')})"
        )
    if not report.get("data_overview"):
        for key, value in metrics.items():
            lines.append(f"- {key}: {value}")

    funnel = report.get("funnel_analysis", {})
    lines.extend(["", "【转化漏斗分析】", funnel.get("summary", "") if isinstance(funnel, dict) else str(funnel)])
    if isinstance(funnel, dict):
        for stage in funnel.get("stages", []):
            lines.append(
                f"- {stage.get('stage', '')}: {stage.get('conversion_rate', '')} "
                f"(行业基准 {stage.get('industry_benchmark', '')}) — {stage.get('analysis', '')}"
            )

    sentiment = report.get("sentiment_analysis", {})
    lines.extend(
        [
            "",
            "【弹幕情绪分析】",
            f"正面 {sentiment.get('positive_percent', 0)}% / "
            f"中性 {sentiment.get('neutral_percent', 0)}% / "
            f"负面 {sentiment.get('negative_percent', 0)}%",
            sentiment.get("summary", ""),
        ]
    )
    keywords = sentiment.get("keywords", {})
    if keywords:
        lines.append(f"正面关键词: {', '.join(keywords.get('positive', []))}")
        lines.append(f"中性关键词: {', '.join(keywords.get('neutral', []))}")
        lines.append(f"负面关键词: {', '.join(keywords.get('negative', []))}")

    lines.append("")
    lines.append("【话术问题诊断】")
    for item in report.get("script_diagnosis", []):
        lines.append(f"- {item.get('issue', '')}")
        lines.append(f"  具体表现: {item.get('manifestation', '')}")
        lines.append(f"  改进建议: {item.get('improvement', '')}")

    lines.append("")
    lines.append("【下场直播优化要点】")
    for point in report.get("next_live_key_points", []):
        lines.append(f"- {point}")

    return "\n".join(lines)


def render_script_tab(provider: str, api_key: str, model: str) -> None:
    col_input, col_output = st.columns([1, 1])

    with col_input:
        st.subheader("📝 商品信息")

        product_name = st.text_input("商品名称", placeholder="例：玻尿酸补水面膜", key="script_product_name")
        product_price = st.text_input("商品价格", placeholder="例：99元/3盒，单盒33元", key="script_product_price")
        selling_points = st.text_area(
            "商品卖点",
            height=150,
            placeholder="每行一个卖点，例如：\n- 三重玻尿酸深层补水\n- 医用级无纺布材质\n- 敏感肌可用\n- 买3送1限时福利",
            key="script_selling_points",
        )
        target_audience = st.text_input(
            "目标人群", placeholder="例：25-35岁都市白领女性，注重护肤", key="script_target_audience"
        )

        st.subheader("🎯 直播设置")

        col_a, col_b = st.columns(2)
        with col_a:
            duration = st.selectbox("直播时长", list(DURATION_MAP.keys()), key="script_duration")
            scene = st.selectbox("直播场景", list(SCENE_MAP.keys()), key="script_scene")
        with col_b:
            style = st.selectbox("话术风格", list(STYLE_MAP.keys()), key="script_style")

        generate_btn = st.button("🚀 生成话术", type="primary", use_container_width=True, key="script_generate")

    with col_output:
        st.subheader("📋 生成结果")

        if generate_btn:
            if not api_key:
                st.error(f"请先在侧边栏输入 {provider} API Key")
            elif not product_name.strip():
                st.error("请输入商品名称")
            elif not product_price.strip():
                st.error("请输入商品价格")
            elif not selling_points.strip():
                st.error("请输入商品卖点")
            elif not target_audience.strip():
                st.error("请输入目标人群")
            else:
                with st.spinner("AI 正在为你撰写直播话术，请稍候..."):
                    try:
                        script = generate_script(
                            provider=provider,
                            api_key=api_key,
                            model=model,
                            product_name=product_name.strip(),
                            product_price=product_price.strip(),
                            selling_points=selling_points.strip(),
                            target_audience=target_audience.strip(),
                            duration=duration,
                            scene=scene,
                            style=style,
                        )
                        st.session_state["generated_script"] = script
                        st.session_state["download_meta"] = {
                            "product_name": product_name.strip(),
                            "product_price": product_price.strip(),
                            "duration": duration,
                            "scene": scene,
                            "style": style,
                        }
                    except Exception as e:
                        st.error(f"生成失败：{e}")
                        st.info("请检查 API Key 是否有效、账户余额是否充足，以及网络连接是否正常。")

        if "generated_script" in st.session_state:
            script = st.session_state["generated_script"]
            meta = st.session_state["download_meta"]

            st.markdown(script)

            download_content = format_download_content(
                product_name=meta["product_name"],
                product_price=meta["product_price"],
                duration=meta["duration"],
                scene=meta["scene"],
                style=meta["style"],
                script=script,
            )
            safe_name = meta["product_name"].replace(" ", "_")[:20]
            st.download_button(
                label="📥 下载话术 (TXT)",
                data=download_content,
                file_name=f"直播话术_{safe_name}.txt",
                mime="text/plain",
                use_container_width=True,
                key="script_download",
            )
        else:
            st.info("填写左侧信息后，点击「生成话术」即可在此查看结果")
            with st.expander("预览输出结构"):
                for section in OUTPUT_SECTIONS:
                    st.markdown(f"- **{section}**")


def render_review_tab(provider: str, api_key: str, model: str) -> None:
    col_input, col_output = st.columns([1, 1])

    with col_input:
        st.subheader("📊 直播基础数据")

        with st.form("review_form", clear_on_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                live_duration = st.number_input("直播时长（分钟）", min_value=1, value=60, step=1)
                peak_viewers = st.number_input("观看人数峰值", min_value=0, value=500, step=10)
                avg_viewers = st.number_input("场均观看人数", min_value=0, value=200, step=10)
                product_clicks = st.number_input("商品点击次数", min_value=0, value=80, step=1)
            with col2:
                orders = st.number_input("实际下单数", min_value=0, value=15, step=1)
                payment_amount = st.number_input("实际支付金额（元）", min_value=0.0, value=1500.0, step=100.0)
                preview_rate = calc_conversion_rate(int(orders), int(avg_viewers))
                st.metric(
                    label="观看→下单转化率（自动计算）",
                    value=f"{preview_rate:.2f}%",
                    help="计算公式：实际下单数 ÷ 场均观看人数 × 100%",
                )

            st.divider()
            st.markdown("**直播互动数据**")

            bullet_keywords = st.text_area(
                "弹幕关键词",
                height=80,
                placeholder="用户高频提到的词，例如：\n好用、太贵了、怎么买、发货快吗、颜色",
            )
            positive_feedback = st.text_area(
                "用户反馈（正面）",
                height=80,
                placeholder="观众表达的正面评价，例如：\n质感不错、比专柜便宜、主播讲得很清楚",
            )
            user_questions = st.text_area(
                "用户问题（高频）",
                height=80,
                placeholder="弹幕里问得最多的问题，例如：\n有没有运费险？能不能退换？适合什么肤质？",
            )

            st.divider()
            st.markdown("**话术复盘**")

            self_eval = st.multiselect(
                "话术自评（可多选）",
                options=SELF_EVAL_OPTIONS,
                default=[],
            )
            optimization_focus = st.selectbox("优化需求", options=OPTIMIZATION_OPTIONS)

            submitted = st.form_submit_button("📊 生成复盘报告", type="primary", use_container_width=True)

    with col_output:
        st.subheader("📈 复盘结果")

        if submitted:
            if not api_key:
                st.error(f"请先在侧边栏输入 {provider} API Key")
            elif avg_viewers <= 0:
                st.error("场均观看人数必须大于 0")
            else:
                metrics = calc_live_metrics(
                    live_duration=float(live_duration),
                    peak_viewers=int(peak_viewers),
                    avg_viewers=int(avg_viewers),
                    product_clicks=int(product_clicks),
                    orders=int(orders),
                    payment_amount=float(payment_amount),
                )
                funnel = build_funnel_data(metrics)

                with st.spinner("AI 正在分析直播数据，生成复盘报告..."):
                    try:
                        report = generate_review_report(
                            provider=provider,
                            api_key=api_key,
                            model=model,
                            metrics=metrics,
                            funnel=funnel,
                            bullet_keywords=bullet_keywords.strip(),
                            positive_feedback=positive_feedback.strip(),
                            user_questions=user_questions.strip(),
                            self_eval=self_eval,
                            optimization_focus=optimization_focus,
                        )
                        st.session_state["review_metrics"] = metrics
                        st.session_state["review_funnel"] = funnel
                        st.session_state["review_report"] = report
                    except Exception as e:
                        st.error(f"生成失败：{e}")
                        st.info("请检查 API Key 是否有效、账户余额是否充足，以及网络连接是否正常。")

        if "review_report" in st.session_state:
            metrics = st.session_state["review_metrics"]
            funnel = st.session_state["review_funnel"]
            report = st.session_state["review_report"]

            render_summary_card(metrics, report)

            st.markdown("#### 1. 数据概览")
            data_overview = report.get("data_overview", [])
            if data_overview:
                st.dataframe(
                    [
                        {
                            "指标": item.get("metric", ""),
                            "本场数值": item.get("value", ""),
                            "行业平均": item.get("industry_avg", ""),
                            "对比": item.get("comparison", ""),
                            "点评": item.get("comment", ""),
                        }
                        for item in data_overview
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                overview_rows = [{"指标": k, "数值": v} for k, v in metrics.items()]
                st.dataframe(overview_rows, use_container_width=True, hide_index=True)

            st.markdown("#### 2. 转化漏斗分析")
            st.dataframe(funnel, use_container_width=True, hide_index=True)
            funnel_data = report.get("funnel_analysis", {})
            if isinstance(funnel_data, dict):
                st.markdown(funnel_data.get("summary", ""))
                stages = funnel_data.get("stages", [])
                if stages:
                    st.dataframe(
                        [
                            {
                                "环节": s.get("stage", ""),
                                "转化率": s.get("conversion_rate", ""),
                                "行业基准": s.get("industry_benchmark", ""),
                                "分析": s.get("analysis", ""),
                            }
                            for s in stages
                        ],
                        use_container_width=True,
                        hide_index=True,
                    )
            else:
                st.markdown(str(funnel_data))

            st.markdown("#### 3. 弹幕情绪分析")
            sentiment = report.get("sentiment_analysis", {})
            s_col1, s_col2, s_col3 = st.columns(3)
            s_col1.metric("正面", f"{sentiment.get('positive_percent', 0)}%")
            s_col2.metric("中性", f"{sentiment.get('neutral_percent', 0)}%")
            s_col3.metric("负面", f"{sentiment.get('negative_percent', 0)}%")
            st.markdown(sentiment.get("summary", ""))
            keywords = sentiment.get("keywords", {})
            if keywords:
                kw_col1, kw_col2, kw_col3 = st.columns(3)
                with kw_col1:
                    st.markdown("**正面关键词**")
                    for kw in keywords.get("positive", []):
                        st.markdown(f"- {kw}")
                with kw_col2:
                    st.markdown("**中性关键词**")
                    for kw in keywords.get("neutral", []):
                        st.markdown(f"- {kw}")
                with kw_col3:
                    st.markdown("**负面关键词**")
                    for kw in keywords.get("negative", []):
                        st.markdown(f"- {kw}")
            with st.expander("查看情绪分析 JSON"):
                st.json(sentiment)

            st.markdown("#### 4. 话术问题诊断")
            for item in report.get("script_diagnosis", []):
                st.markdown(
                    f"**🔍 {item.get('issue', '')}**  \n"
                    f"- **具体表现**：{item.get('manifestation', '')}  \n"
                    f"- **改进建议**：{item.get('improvement', '')}"
                )

            st.markdown("#### 5. 下场直播优化要点")
            for i, point in enumerate(report.get("next_live_key_points", []), 1):
                st.markdown(f"{i}. {point}")

            with st.expander("查看完整 JSON 报告"):
                st.json(report)

            st.download_button(
                label="📥 下载复盘报告 (TXT)",
                data=format_review_download(metrics, report),
                file_name="直播复盘报告.txt",
                mime="text/plain",
                use_container_width=True,
                key="review_download",
            )
        else:
            st.info("填写左侧表单后，点击「生成复盘报告」即可在此查看分析结果")
            with st.expander("预览输出结构"):
                st.markdown(
                    """
- **复盘报告摘要卡片**：综合评分 + 核心指标
- **数据概览**：关键指标 vs 行业平均
- **转化漏斗分析**：观看→点击→下单→支付
- **弹幕情绪分析**：正/中/负面占比 + 关键词
- **话术问题诊断**：具体表现 + 改进建议
- **下场直播优化要点**：3 条核心改进建议
                    """
                )


# ── Tab3：高光剪辑 ─────────────────────────────────────────
def parse_timestamp(ts: str) -> int:
    """将 MM:SS 或 HH:MM:SS 解析为秒数。"""
    ts = ts.strip()
    if not ts:
        return 0
    parts = ts.split(":")
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return 0
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    if len(nums) == 3:
        return nums[0] * 3600 + nums[1] * 60 + nums[2]
    return 0


def parse_duration_text(duration_text: str) -> int:
    """从时长描述中估算总秒数，用于时间轴展示。"""
    if not duration_text:
        return 3600
    match = re.search(r"(\d+)\s*小时", duration_text)
    hours = int(match.group(1)) if match else 0
    match = re.search(r"(\d+)\s*分钟", duration_text)
    minutes = int(match.group(1)) if match else 0
    if hours or minutes:
        return hours * 3600 + minutes * 60
    ts_seconds = parse_timestamp(duration_text)
    return ts_seconds if ts_seconds > 0 else 3600


def heat_stars(score: int) -> str:
    score = max(1, min(5, score))
    return "⭐" * score + "☆" * (5 - score)


def build_highlight_system_prompt() -> str:
    return """你是一位专业的直播短视频剪辑师和内容分发顾问，擅长从直播录像中识别高光时刻并制定剪辑方案。

## 任务
根据用户提供的高光时段标注、弹幕数据和剪辑设置，生成可直接执行的高光片段剪辑方案。

## 分析原则
1. 热度优先：结合弹幕高峰数据判断片段传播潜力
2. 节奏紧凑：每段剪辑方案符合短视频平台节奏，开头3秒要有钩子
3. 可执行：剪辑建议具体到"保留什么、删除什么、怎么转场"
4. 平台适配：根据竖屏/横屏设置给出对应平台建议
5. 类型识别：准确判断内容类型（抽奖/产品/价格/互动）

## 输出格式（严格遵守）
只输出一个 JSON 对象：

{
  "summary": "一句话总结本场直播的高光剪辑策略",
  "timeline": [
    {
      "timestamp": "00:05",
      "end_timestamp": "00:20",
      "duration_seconds": 15,
      "content_type": "抽奖",
      "title": "开场抽奖热场",
      "description": "该时刻发生了什么",
      "heat_index": 4
    }
  ],
  "highlights": [
    {
      "rank": 1,
      "timestamp": "01:15",
      "end_timestamp": "01:45",
      "duration_seconds": 30,
      "content_type": "价格",
      "title": "价格公布引爆弹幕",
      "description": "片段内容概述",
      "heat_index": 5,
      "editing_advice": {
        "keep": ["必须保留的画面/话术1", "必须保留的画面/话术2"],
        "cut": ["建议删除的拖沓部分1", "建议删除的拖沓部分2"],
        "tips": "剪辑技巧：怎么剪、转场、配乐、字幕建议"
      }
    }
  ],
  "distribution": {
    "platforms": [
      {
        "platform": "抖音",
        "suitability": "高/中/低",
        "reason": "为什么适合",
        "caption_template": "可直接使用的配文模板",
        "hashtags": ["#话题1", "#话题2", "#话题3"]
      }
    ],
    "format_tips": "竖屏/横屏的具体拍摄和发布建议"
  },
  "priority_ranking": [
    {
      "rank": 1,
      "timestamp": "01:15",
      "title": "价格公布",
      "score_reason": "按热度和转化效果排序的理由"
    }
  ]
}

注意：
- highlights 数量必须等于用户要求的片段数量
- heat_index 为 1-5 整数，5 代表弹幕热度最高
- content_type 只能是：抽奖、产品、价格、互动
- priority_ranking 按热度/转化效果降序排列
- 每条剪辑建议要说清楚"怎么做\""""


def build_highlight_user_prompt(
    video_duration: str,
    video_url: str,
    highlight_moments: str,
    bullet_data: str,
    clip_count: int,
    clip_duration: str,
    output_formats: list[str],
) -> str:
    formats_text = "、".join(output_formats) if output_formats else "竖屏"
    duration_seconds = int(re.sub(r"\D", "", clip_duration) or 30)

    return f"""请根据以下直播录像信息，生成高光片段剪辑方案。

## 直播录像
视频时长：{video_duration}
视频URL：{video_url or '未提供（模拟分析）'}

## 高光时段标注
{highlight_moments or '未提供，请根据弹幕数据推断可能的高光时刻'}

## 弹幕数据
{bullet_data or '未提供'}

## 剪辑设置
- 片段数量：{clip_count} 个
- 每段时长：{clip_duration}（约 {duration_seconds} 秒）
- 输出格式：{formats_text}

## 输出要求
1. 高光时间轴：列出每个高光点的时刻、时长、内容描述
2. 每个高光片段详情：时间点、内容类型、弹幕热度指数（1-5星）、剪辑建议
3. 短视频分发建议：适合平台、配文模板、话题标签
4. 剪辑优先级排序：按热度/转化效果排序

风格要求：专业、简洁、可执行。每条建议说清楚"怎么剪"。"""


def generate_highlight_plan(
    provider: str,
    api_key: str,
    model: str,
    video_duration: str,
    video_url: str,
    highlight_moments: str,
    bullet_data: str,
    clip_count: int,
    clip_duration: str,
    output_formats: list[str],
) -> dict:
    client = create_ai_client(provider, api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": build_highlight_system_prompt()},
            {
                "role": "user",
                "content": build_highlight_user_prompt(
                    video_duration,
                    video_url,
                    highlight_moments,
                    bullet_data,
                    clip_count,
                    clip_duration,
                    output_formats,
                ),
            },
        ],
        temperature=0.7,
        max_tokens=4096,
        response_format={"type": "json_object"},
    )
    return parse_json_response(response.choices[0].message.content)


def render_timeline_ascii(
    total_seconds: int,
    timeline: list[dict],
    clip_duration_label: str,
) -> str:
    width = 52
    clip_sec = int(re.sub(r"\D", "", clip_duration_label) or 30)

    def pos(seconds: int) -> int:
        if total_seconds <= 0:
            return 0
        return min(width - 1, max(0, int(seconds / total_seconds * (width - 1))))

    start_label = "00:00"
    end_m, end_s = divmod(total_seconds, 60)
    end_h, end_m = divmod(end_m, 60)
    end_label = f"{end_h:02d}:{end_m:02d}:{end_s:02d}" if end_h else f"{end_m:02d}:{end_s:02d}"

    bar = ["─"] * width
    for item in timeline:
        ts = parse_timestamp(item.get("timestamp", "00:00"))
        p = pos(ts)
        bar[p] = "🔴"

    dash_count = max(10, width - len(start_label) - len(end_label) - 4)
    lines = [
        "```",
        f"🎬 高光时间轴  [{start_label} {'─' * dash_count} {end_label}]",
        "",
        f"    {''.join(bar)}",
        "",
    ]

    for item in timeline:
        ts = item.get("timestamp", "")
        end_ts = item.get("end_timestamp", "")
        dur = item.get("duration_seconds", clip_sec)
        ctype = item.get("content_type", "")
        icon = CONTENT_TYPE_ICONS.get(ctype, "✨")
        heat = heat_stars(item.get("heat_index", 3))
        desc = item.get("description", "")
        p = pos(parse_timestamp(ts))
        pointer = " " * p + "▲"
        lines.append(pointer)
        lines.append(
            f"    {icon} {ts} → {end_ts}  │ {dur}秒 │ {ctype} │ {heat}  │ {desc}"
        )
        lines.append("")

    lines.append("```")
    return "\n".join(lines)


def format_highlight_download(plan: dict, video_duration: str, clip_duration: str) -> str:
    lines = [
        "=" * 50,
        "AI直播高光剪辑方案",
        "=" * 50,
        "",
        f"视频时长：{video_duration}",
        f"片段时长：{clip_duration}",
        "",
        "【策略摘要】",
        plan.get("summary", ""),
        "",
        "【剪辑优先级排序】",
    ]
    for item in plan.get("priority_ranking", []):
        lines.append(
            f"{item.get('rank', '')}. [{item.get('timestamp', '')}] "
            f"{item.get('title', '')} — {item.get('score_reason', '')}"
        )

    lines.append("")
    lines.append("【高光片段详情】")
    for hl in plan.get("highlights", []):
        lines.append(f"\n--- 片段 {hl.get('rank', '')} ---")
        lines.append(f"时间点：{hl.get('timestamp', '')} → {hl.get('end_timestamp', '')}")
        lines.append(f"内容类型：{hl.get('content_type', '')}")
        lines.append(f"热度指数：{heat_stars(hl.get('heat_index', 3))}")
        lines.append(f"描述：{hl.get('description', '')}")
        advice = hl.get("editing_advice", {})
        lines.append("保留：")
        for k in advice.get("keep", []):
            lines.append(f"  + {k}")
        lines.append("删除：")
        for c in advice.get("cut", []):
            lines.append(f"  - {c}")
        lines.append(f"剪辑技巧：{advice.get('tips', '')}")

    lines.append("")
    lines.append("【短视频分发建议】")
    dist = plan.get("distribution", {})
    lines.append(dist.get("format_tips", ""))
    for p in dist.get("platforms", []):
        lines.append(f"\n[{p.get('platform', '')}] 适配度：{p.get('suitability', '')}")
        lines.append(f"  原因：{p.get('reason', '')}")
        lines.append(f"  配文：{p.get('caption_template', '')}")
        lines.append(f"  标签：{' '.join(p.get('hashtags', []))}")

    return "\n".join(lines)


def render_highlight_tab(provider: str, api_key: str, model: str) -> None:
    st.markdown("##### 帮商家自动识别直播精彩时刻，生成可用于短视频分发的高光片段")

    col_input, col_output = st.columns([1, 1])

    with col_input:
        with st.form("highlight_form", clear_on_submit=False):
            st.subheader("📹 直播录像")
            video_duration = st.text_input(
                "视频时长",
                placeholder="例：1小时30分钟 / 90分钟 / 01:30:00",
            )
            video_url = st.text_input(
                "视频 URL（可选）",
                placeholder="https://example.com/live-recording.mp4",
            )

            st.divider()
            st.subheader("⏱️ 高光时段标注")
            highlight_moments = st.text_area(
                "时间点 + 描述（每行一条）",
                height=130,
                placeholder="00:05 - 开场抽奖，吸引大量弹幕\n00:23 - 产品展示，用户提问增多\n01:15 - 价格公布，弹幕爆发",
            )

            st.divider()
            st.subheader("💬 弹幕数据")
            bullet_data = st.text_area(
                "高峰时段弹幕数据",
                height=80,
                placeholder="高峰时段：01:10-01:20\n弹幕数量：350条/分钟\n高峰时间点：01:15",
            )

            st.divider()
            st.subheader("✂️ 剪辑设置")
            set_col1, set_col2 = st.columns(2)
            with set_col1:
                clip_count = st.slider("片段数量", min_value=1, max_value=5, value=3)
                clip_duration = st.selectbox("每段时长", CLIP_DURATION_OPTIONS, index=1)
            with set_col2:
                st.markdown("**输出格式**")
                fmt_vertical = st.checkbox("竖屏（9:16）", value=True)
                fmt_horizontal = st.checkbox("横屏（16:9）", value=False)

            submitted = st.form_submit_button("🎬 生成剪辑方案", type="primary", use_container_width=True)

    with col_output:
        st.subheader("🎞️ 剪辑方案")

        if submitted:
            output_formats = []
            if fmt_vertical:
                output_formats.append("竖屏")
            if fmt_horizontal:
                output_formats.append("横屏")

            if not api_key:
                st.error(f"请先在侧边栏输入 {provider} API Key")
            elif not video_duration.strip():
                st.error("请输入视频时长")
            elif not highlight_moments.strip():
                st.error("请输入高光时段标注")
            elif not output_formats:
                st.error("请至少选择一种输出格式")
            else:
                with st.spinner("AI 正在分析高光时刻，生成剪辑方案..."):
                    try:
                        plan = generate_highlight_plan(
                            provider=provider,
                            api_key=api_key,
                            model=model,
                            video_duration=video_duration.strip(),
                            video_url=video_url.strip(),
                            highlight_moments=highlight_moments.strip(),
                            bullet_data=bullet_data.strip(),
                            clip_count=clip_count,
                            clip_duration=clip_duration,
                            output_formats=output_formats,
                        )
                        st.session_state["highlight_plan"] = plan
                        st.session_state["highlight_meta"] = {
                            "video_duration": video_duration.strip(),
                            "clip_duration": clip_duration,
                            "output_formats": output_formats,
                        }
                    except Exception as e:
                        st.error(f"生成失败：{e}")
                        st.info("请检查 API Key 是否有效、账户余额是否充足，以及网络连接是否正常。")

        if "highlight_plan" in st.session_state:
            plan = st.session_state["highlight_plan"]
            meta = st.session_state["highlight_meta"]
            total_seconds = parse_duration_text(meta["video_duration"])

            st.success(plan.get("summary", "剪辑方案已生成"))

            st.markdown("#### 1. 高光时间轴")
            timeline = plan.get("timeline", plan.get("highlights", []))
            st.markdown(
                render_timeline_ascii(total_seconds, timeline, meta["clip_duration"])
            )

            st.markdown("#### 2. 高光片段详情")
            for hl in plan.get("highlights", []):
                ctype = hl.get("content_type", "")
                icon = CONTENT_TYPE_ICONS.get(ctype, "✨")
                heat = heat_stars(hl.get("heat_index", 3))
                with st.expander(
                    f"🏆 #{hl.get('rank', '')}  {icon} {hl.get('timestamp', '')} "
                    f"| {ctype} | {heat} | {hl.get('title', '')}",
                    expanded=True,
                ):
                    st.markdown(f"**时间段**：{hl.get('timestamp', '')} → {hl.get('end_timestamp', '')}")
                    st.markdown(f"**内容描述**：{hl.get('description', '')}")
                    advice = hl.get("editing_advice", {})
                    st.markdown("**✅ 保留**")
                    for item in advice.get("keep", []):
                        st.markdown(f"- {item}")
                    st.markdown("**❌ 删除**")
                    for item in advice.get("cut", []):
                        st.markdown(f"- {item}")
                    st.markdown(f"**✂️ 剪辑技巧**：{advice.get('tips', '')}")

            st.markdown("#### 3. 短视频分发建议")
            dist = plan.get("distribution", {})
            if dist.get("format_tips"):
                st.info(dist["format_tips"])
            for p in dist.get("platforms", []):
                suitability = p.get("suitability", "")
                badge = "🟢" if suitability == "高" else "🟡" if suitability == "中" else "🔴"
                st.markdown(f"**{badge} {p.get('platform', '')}**（适配度：{suitability}）")
                st.markdown(f"- **推荐理由**：{p.get('reason', '')}")
                st.markdown(f"- **配文模板**：{p.get('caption_template', '')}")
                tags = " ".join(p.get("hashtags", []))
                st.markdown(f"- **话题标签**：{tags}")

            st.markdown("#### 4. 剪辑优先级排序")
            for item in plan.get("priority_ranking", []):
                medal = "🥇" if item.get("rank") == 1 else "🥈" if item.get("rank") == 2 else "🥉" if item.get("rank") == 3 else "📌"
                st.markdown(
                    f"{medal} **#{item.get('rank', '')}** "
                    f"`{item.get('timestamp', '')}` **{item.get('title', '')}**  \n"
                    f"　　{item.get('score_reason', '')}"
                )

            with st.expander("查看完整 JSON 方案"):
                st.json(plan)

            st.download_button(
                label="📥 下载剪辑方案 (TXT)",
                data=format_highlight_download(plan, meta["video_duration"], meta["clip_duration"]),
                file_name="高光剪辑方案.txt",
                mime="text/plain",
                use_container_width=True,
                key="highlight_download",
            )
        else:
            st.info("填写左侧表单后，点击「生成剪辑方案」即可在此查看结果")
            with st.expander("预览输出结构"):
                st.markdown(
                    """
- **高光时间轴**：ASCII 可视化 + 时刻/时长/类型/热度
- **高光片段详情**：保留/删除/剪辑技巧
- **短视频分发建议**：平台适配 + 配文 + 话题标签
- **剪辑优先级排序**：按热度/转化效果排列
                    """
                )


# ── 侧边栏 ──────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ API 设置")
    provider = st.selectbox("API 提供商", list(PROVIDER_CONFIG.keys()), index=0)
    provider_cfg = PROVIDER_CONFIG[provider]
    model = st.selectbox("选择模型", provider_cfg["models"], index=0)
    api_key_input = st.text_input(
        f"{provider} API Key",
        type="password",
        placeholder=provider_cfg["key_placeholder"],
        help=provider_cfg["key_help"],
    )
    api_key = get_api_key(provider, api_key_input)
    st.divider()
    st.markdown("**使用说明**")
    st.markdown(
        """
**🎬 话术生成**
1. 填写商品信息
2. 选择直播参数
3. 点击「生成话术」
4. 可下载 txt 文件

**📊 复盘报告**
1. 填写直播数据表单
2. 勾选话术自评问题
3. 点击「生成复盘报告」
4. 查看分析并下载报告

**🎬 高光剪辑**
1. 填写录像时长和高光标注
2. 设置片段数量和输出格式
3. 点击「生成剪辑方案」
4. 查看时间轴并下载方案
        """
    )

# ── 主界面 ──────────────────────────────────────────────
st.title("🎬 AI直播内容助手")
st.markdown("##### 帮中小商家5分钟生成专业直播话术")
st.divider()

tab_script, tab_review, tab_highlight = st.tabs(
    ["🎬 话术生成", "📊 直播复盘报告", "🎬 高光片段剪辑"]
)

with tab_script:
    render_script_tab(provider, api_key, model)

with tab_review:
    render_review_tab(provider, api_key, model)

with tab_highlight:
    render_highlight_tab(provider, api_key, model)
