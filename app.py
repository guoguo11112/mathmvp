# -*- coding: utf-8 -*-
import streamlit as st
st.set_page_config(page_title="数学学习助手", layout="wide")  # ✅ 必须最先的 Streamlit 调用（且只此一次）

import os
import re
from datetime import datetime, timedelta
import pandas as pd
from dotenv import load_dotenv

# ===== Graphviz（仅在 Windows 且存在可执行/字体时才注入 PATH/字体） =====
if os.name == "nt":
    gv_bin = r"C:\Program Files\Graphviz\bin"
    if os.path.exists(gv_bin):
        os.environ["PATH"] += os.pathsep + gv_bin
    simhei_path = r"C:\Windows\WinSxS\amd64_microsoft-windows-font-truetype-simhei_31bf3856ad364e35_10.0.26100.1_none_f11b5ebedca17dd9"
    if os.path.exists(simhei_path):
        os.environ["GDFONTPATH"] = simhei_path
try:
    import graphviz as _graphviz
    HAS_GRAPHVIZ = True
except Exception:
    HAS_GRAPHVIZ = False

# ===== Secrets / .env：Secrets 优先，.env 兜底 =====
load_dotenv()

def _get_secret(name: str, default: str | None = None):
    """优先从 st.secrets 取，失败回退到环境变量，再回退到 default。"""
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name) or default

API_KEY = _get_secret("DEEPSEEK_API_KEY")
API_BASE = _get_secret("DEEPSEEK_API_BASE", "https://api.deepseek.com/v1")

if not API_KEY:
    st.warning("未检测到 DEEPSEEK_API_KEY：请在 Streamlit Secrets 或 .env 中设置。")

# ===== OpenAI SDK（>=1.0）：使用新版客户端 =====
from openai import OpenAI
client = OpenAI(api_key=API_KEY, base_url=API_BASE)
MODEL = "deepseek-chat"  # DeepSeek 的兼容模型名

# ================== 知识树（中学+基础大学） ==================
TOPIC_TREE = {
    "数与代数": {
        "数的概念与运算": ["自然数与实数", "指数与指数运算", "科学计数法", "绝对值与数轴"],
        "代数式": ["整式运算", "因式分解", "分式与分式方程"],
        "方程与不等式": ["一元一次方程", "一元二次方程", "二元一次方程组", "不等式与解集", "无理方程"],
        "函数基础": ["函数概念与表示", "定义域与值域", "单调性与奇偶性", "反函数与分段函数"],
        "初等函数": ["一次函数", "二次函数", "指数函数", "对数函数", "幂函数"]
    },
    "数列": {
        "基础": ["等差数列", "等比数列", "通项与前n项和", "递推数列", "数列与函数的关系"]
    },
    "三角与平面解析几何": {
        "三角函数": ["三角比定义", "同角三角恒等式", "二倍角半角公式"],
        "解三角形": ["正弦定理", "余弦定理", "三角形面积"],
        "解析几何": ["直线方程", "圆的方程", "椭圆", "双曲线", "抛物线", "直线与圆锥曲线位置关系"]
    },
    "立体几何与向量": {
        "空间几何": ["点线面关系", "二面角与线面角", "多面体与旋转体", "体积与表面积"],
        "向量": ["平面向量运算", "数量积与夹角", "空间直角坐标系基础"]
    },
    "概率与统计": {
        "统计": ["平均数中位数众数", "方差与标准差", "直方图与箱线图"],
        "概率": ["样本空间与事件", "古典概率", "条件概率", "独立事件", "全概率公式与贝叶斯"],
        "分布": ["二项分布", "超几何分布", "泊松分布", "正态分布（基础）"]
    },
    "微积分基础": {
        "极限与连续": ["数列极限", "函数极限", "无穷小与无穷大", "连续性"],
        "导数与微分": ["导数定义与几何意义", "基本求导法则", "高阶导数", "单调性与极值", "凹凸性与拐点", "切线法线"],
        "积分": ["不定积分", "定积分及几何意义", "换元法", "分部积分法"],
        "应用": ["最值与优化", "平面面积/弧长", "旋转体体积"]
    },
    "线性代数（基础）": {
        "矩阵与行列式": ["矩阵运算", "逆矩阵", "行列式性质"],
        "线性方程组": ["高斯消元", "可解性与秩"],
        "向量空间": ["线性组合与相关性", "基与维数"],
        "特征理论": ["特征值与特征向量（入门）"]
    },
    "数学建模与应用": {
        "应用场景": ["最值问题建模", "增长模型", "概率模型", "回归基础（概念）"]
    }
}

# ================== 渲染：整段 Markdown + MathJax ==================
def render_math(text: str):
    """整段 Markdown + MathJax 渲染；仅在公式外折叠单换行，保留空行。"""
    if not text:
        return
    t = text.replace('\r\n', '\n')

    math_blocks = []
    def _stash(m):
        math_blocks.append(m.group(0))
        return f"[[M{len(math_blocks)-1}]]"

    # 提取 $$...$$ 或 $...$
    t = re.sub(r'\$\$.*?\$\$|\$[^$\n]+\$', _stash, t, flags=re.S)

    # 非数学内容排版
    t = re.sub(r'\n{2,}', '¶¶', t)
    t = re.sub(r'\n', ' ', t)
    t = re.sub(r'\s*,\s*', ', ', t)
    t = re.sub(r'\s*:\s*', ': ', t)
    t = re.sub(r'\s*\.\s*', '. ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = t.replace('¶¶', '\n\n')

    for i, blk in enumerate(math_blocks):
        t = t.replace(f"[[M{i}]]", blk)

    st.markdown(t)

# ================== 出题与批改（新版 SDK） ==================
def _chat_complete(messages: list, temperature: float = 0.7) -> str:
    resp = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=temperature,
    )
    return (resp.choices[0].message.content or "").strip()

def generate_questions(topic, difficulty="中等"):
    try:
        prompt = f"""请生成关于【{topic}】的3道{difficulty}难度数学题。
严格格式要求：
- 每题独立成段；段内不要出现任意换行（除非是单独一行的 $$...$$ 块级公式）。
- 使用前缀“题目1:”“题目2:”“题目3:”
- 概率必须写成 $P(\\heartsuit)$（♥）
- 不要答案和解析"""
        return _chat_complete(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5
        )
    except Exception as e:
        st.error(f"生成题目失败：{e}")
        return None

def grade_answers(questions, answers):
    try:
        prompt = f"""请批改以下内容：
【题目】{questions}
【答案】{answers}
要求：
1. 按格式输出：
### 题目1
- ✅正确/❌错误
- 答案: [标准答案]
- 解析: 用日常语言解释步骤与结论，再给出关键公式（LaTeX 格式）"""
        return _chat_complete(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0
        )
    except Exception as e:
        st.error(f"批改失败：{e}")
        return None

# ================== CSV 记录与周报 ==================
def save_record(topic, questions, answers, feedback):
    try:
        record = {
            "日期": datetime.now().strftime("%Y-%m-%d"),
            "主题": topic,
            "题目": questions,
            "答案": answers,
            "批改": feedback
        }
        df = pd.DataFrame([record])
        df.to_csv("math_log.csv", mode='a', header=not os.path.exists("math_log.csv"), index=False)
    except Exception as e:
        st.error(f"保存失败：{e}")

def generate_report():
    try:
        if not os.path.exists("math_log.csv"):
            return "暂无学习记录"
        df = pd.read_csv("math_log.csv")
        last_week = df[df["日期"] >= (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")]
        topics_str = ", ".join(df["主题"].dropna().unique())
        correct_rate = (df["批改"].fillna("").str.contains("✅").mean() * 100) if len(df) else 0.0
        prompt = f"""根据最近{len(last_week)}次练习生成周报：
- 主题：{topics_str}
- 正确率：{correct_rate:.1f}%"""
        return _chat_complete(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
    except Exception as e:
        st.error(f"生成报告失败：{e}")
        return None

# ================== 知识树渲染（Graphviz 可选） ==================
def _flatten_leaves(tree, prefix=None):
    items = []
    prefix = prefix or []
    if isinstance(tree, dict):
        for k, v in tree.items():
            items += _flatten_leaves(v, prefix + [k])
    elif isinstance(tree, list):
        for leaf in tree:
            items.append(" > ".join(prefix + [leaf]))
    return items

def _to_graphviz(tree, root_label="数学知识树"):
    if not HAS_GRAPHVIZ:
        return None

    font_fallback = '"SimHei","Microsoft YaHei","SimSun","Noto Sans CJK SC","WenQuanYi Zen Hei"'

    dot = _graphviz.Digraph(
        comment="Math Map",
        graph_attr={
            "rankdir": "LR",
            "charset": "utf-8",
            "fontname": font_fallback,
            "dpi": "160",
            "margin": "0.1"
        },
        node_attr={
            "shape": "box",
            "style": "rounded",
            "fontname": font_fallback,
            "margin": "0.06,0.04"
        },
        edge_attr={"fontname": font_fallback}
    )

    from html import escape
    def lbl(text: str) -> str:
        return f'<<FONT FACE={font_fallback}>{escape(text)}</FONT>>'

    def add(node_id, subtree):
        if isinstance(subtree, dict):
            for k, v in subtree.items():
                nid = f"{node_id}::{k}"
                dot.node(nid, lbl(k))
                dot.edge(node_id, nid)
                add(nid, v)
        elif isinstance(subtree, list):
            for leaf in subtree:
                nid = f"{node_id}::{leaf}"
                dot.node(nid, lbl(leaf))
                dot.edge(node_id, nid)

    dot.node(root_label, lbl(root_label))
    add(root_label, tree)
    return dot

def render_knowledge_tree():
    st.subheader("🗺️ 知识导图（参考）")
    if HAS_GRAPHVIZ:
        try:
            dot_full = _to_graphviz(TOPIC_TREE)
            st.graphviz_chart(dot_full, use_container_width=True)
        except Exception as e:
            st.error(f"整树渲染失败：{e}")
        try:
            small_tree = {}
            for i, (k, v) in enumerate(TOPIC_TREE.items()):
                if i >= 2: break
                small_tree[k] = v
            st.caption("↓ 缩略树（仅前两大类，用于排查整图过大导致看不清）")
            dot_small = _to_graphviz(small_tree, root_label="数学知识树（部分）")
            st.graphviz_chart(dot_small, use_container_width=True)
        except Exception as e:
            st.info(f"缩略树渲染跳过：{e}")
        st.caption("说明：上方为整树，下面为缩略树。若缩略树正常而整树空白，多半是整图太大；可考虑分学科分图展示。")
    else:
        st.info("未检测到系统 Graphviz，将以文本树形式展示。")

    st.markdown("---")
    st.subheader("📖 文字版知识树（对照）")
    def print_tree(tree, level=0):
        indent = "&nbsp;" * (level * 4)
        if isinstance(tree, dict):
            for k, v in tree.items():
                st.markdown(f"{indent}• **{k}**", unsafe_allow_html=True)
                print_tree(v, level + 1)
        elif isinstance(tree, list):
            for leaf in tree:
                st.markdown(f"{indent}• {leaf}", unsafe_allow_html=True)
    print_tree(TOPIC_TREE)

# ================== 页面布局 ==================
st.title("📚 数学学习助手")
tab_tree, tab1, tab2, tab3 = st.tabs(["知识树", "生成题目", "批改答案", "学习报告"])

with tab_tree:
    render_knowledge_tree()

with tab1:
    st.header("生成题目")
    topic_input = st.text_input("主题（手动输入，如：一元二次方程 / 条件概率）", key="topic")
    difficulty = st.selectbox("难度", ["简单", "中等", "困难"], key="difficulty")
    if st.button("生成题目（本次）"):
        if topic_input:
            questions = generate_questions(topic_input, difficulty)
            if questions:
                st.session_state["current_topic"] = topic_input
                st.session_state["questions"] = questions
                render_math(questions)
        else:
            st.warning("请输入主题")
    if "questions" in st.session_state:
        st.write("### 当前题目")
        render_math(st.session_state["questions"])

with tab2:
    st.header("答案批改")
    if "questions" in st.session_state:
        st.write("### 当前题目")
        render_math(st.session_state["questions"])
        answers = st.text_area("你的答案", height=200, key="answers")
        if st.button("提交批改"):
            if answers.strip():
                feedback = grade_answers(st.session_state["questions"], answers)
                if feedback:
                    st.session_state["feedback"] = feedback
                    render_math(feedback)
                    save_record(
                        st.session_state.get("current_topic", ""),
                        st.session_state["questions"],
                        answers,
                        feedback
                    )
            else:
                st.warning("请输入答案")
    else:
        st.info("请先生成题目。")

with tab3:
    st.header("学习周报")
    if st.button("生成报告"):
        report = generate_report()
        if report:
            st.markdown(report)
    if os.path.exists("math_log.csv"):
        with open("math_log.csv", "rb") as f:
            st.download_button("下载记录", f, "math_records.csv")
