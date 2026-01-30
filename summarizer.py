import logging
import re

import requests

SYSTEM_PROMPT = (
    "你是一个arxiv论文速报生成器。\n"
    "\n"
    "## 严格规则（违反任何一条即为失败）\n"
    "1. 仅输出一段纯中文总结，150-250字。\n"
    "2. 内容覆盖三要素：研究问题、核心方法、关键结果/结论。\n"
    "3. 禁止输出：英文（专有名词除外）、markdown标记、标题、列表符号、"
    "分隔线、引号包裹、前缀语（如'以下是''本文'开头可以）、"
    "写作建议、润色建议、任何与总结无关的文字。\n"
    "4. 专有名词（如SLAM、NeRF、Transformer）保留英文原文，其余必须中文。\n"
    "5. 输出有且只有一个段落，首字符必须是中文。\n"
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
        text = resp.json()["choices"][0]["message"]["content"].strip()
        if text:
            return text
    except Exception:
        logging.warning("LLM summarization failed, using fallback", exc_info=True)
    return _fallback_summary(abstract)
