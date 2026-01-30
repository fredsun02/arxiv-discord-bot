import logging
import re

import requests

SYSTEM_PROMPT = (
    "你是arxiv论文速报生成器。用户给你一篇论文的标题和摘要，"
    "你只需输出一段中文总结（150-250字）。\n"
    "规则：\n"
    "- 覆盖三要素：研究问题、核心方法、关键结果\n"
    "- 专有名词保留英文，其余中文\n"
    "- 输出必须是单一段落的纯文本，禁止markdown、列表、标题、分隔线\n"
    "- 禁止输出任何建议、点评、后续服务提示\n"
    "- 严禁超过250字"
)

ONE_SHOT_TITLE = (
    "GS-LIVO: Real-Time LiDAR, Inertial, and Visual Multi-sensor Fused "
    "Odometry with Gaussian Mapping"
)
ONE_SHOT_ABSTRACT = (
    "Constructing a high-fidelity dense map in real time while "
    "simultaneously achieving accurate state estimation is a fundamental "
    "challenge in robotics. Recent advancements in 3D Gaussian Splatting "
    "(3DGS) have demonstrated its potential in real-time dense mapping "
    "through novel view synthesis. However, existing 3DGS-based mapping "
    "methods often rely on external positioning systems for pose estimation. "
    "This paper introduces GS-LIVO, a tightly-coupled multi-sensor fusion "
    "framework that integrates LiDAR, inertial, and visual data to achieve "
    "real-time odometry and dense Gaussian map construction without external "
    "localization. Our system consists of two parallel modules: a LiDAR-"
    "Inertial-Visual odometry module for real-time state estimation and a "
    "Gaussian mapping module for incremental 3D reconstruction. Experiments "
    "on public datasets show that GS-LIVO achieves state-of-the-art "
    "accuracy in both localization and novel view rendering quality."
)
ONE_SHOT_ANSWER = (
    "本文提出GS-LIVO，一种融合激光雷达、惯性测量和视觉数据的紧耦合多传感器框架，"
    "旨在解决机器人同时进行高精度状态估计与高保真稠密建图的难题。"
    "该系统包含两个并行模块：激光雷达-惯性-视觉里程计模块负责实时位姿估计，"
    "高斯建图模块基于3D Gaussian Splatting实现增量式三维重建，"
    "无需依赖外部定位系统。在公开数据集上的实验表明，"
    "GS-LIVO在定位精度和新视角渲染质量上均达到了当前最优水平。"
)


def _fallback_summary(abstract):
    if not abstract:
        return ""
    sentences = re.split(r"(?<=[.!?])\s+", abstract.strip())
    return " ".join(sentences[:3])


def _clean_output(text):
    """Strip markdown artifacts and trailing suggestions from LLM output."""
    lines = text.strip().splitlines()
    cleaned = []
    for line in lines:
        stripped = line.strip()
        # Skip markdown headings, dividers, empty lines
        if not stripped or stripped.startswith("#") or re.match(r"^[-=*]{3,}$", stripped):
            continue
        # Stop at suggestion/offer blocks
        if re.match(r"^(如果你|如需|需要我|我可以|接下来)", stripped):
            break
        # Strip markdown bold/italic and list bullets
        stripped = re.sub(r"\*{1,2}(.*?)\*{1,2}", r"\1", stripped)
        stripped = re.sub(r"^[-*+]\s+", "", stripped)
        stripped = re.sub(r"^\d+[.)]\s*", "", stripped)
        # Strip label prefixes like "目标：" "方法：" that indicate list-style
        stripped = re.sub(r"^(目标|方法|结果|结论|数据|难点|评测方法|实验结果|关键观察|核心内容|核心贡献)[:：]\s*", "", stripped)
        if stripped:
            cleaned.append(stripped)
    result = "".join(cleaned)
    # Trim to ~350 chars hard ceiling (Chinese chars)
    if len(result) > 350:
        # Cut at last sentence boundary within limit
        cut = result[:350]
        last_period = max(cut.rfind("。"), cut.rfind("；"))
        if last_period > 100:
            result = result[:last_period + 1]
        else:
            result = cut + "..."
    return result


def summarize_paper(title, abstract, base_url, api_key, model):
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content":
                f"Title: {ONE_SHOT_TITLE}\n\nAbstract: {ONE_SHOT_ABSTRACT}"},
            {"role": "assistant", "content": ONE_SHOT_ANSWER},
            {"role": "user", "content":
                f"Title: {title}\n\nAbstract: {abstract}"},
        ],
        "temperature": 0.3,
        "max_tokens": 400,
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=30)
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()
        if raw:
            return _clean_output(raw)
    except Exception:
        logging.warning("LLM summarization failed, using fallback", exc_info=True)
    return _fallback_summary(abstract)
