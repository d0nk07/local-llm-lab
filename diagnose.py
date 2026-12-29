"""本地推理优化实验室诊断模块：纯函数、无副作用，仅用标准库。"""

# 经验提示阈值：只用于报告现象，不做因果推断
LOW_RAM_MIB = 4096  # 可用内存(MiB)低于该值提示低内存
SPREAD_RATIO = 0.2  # 解码tps极差/均值超过该比例提示波动


def _is_num(v):
    """有效数值判定：排除布尔、None与其他非数值。"""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _nums(rows, key):
    """收集字段有效数值，缺失值直接忽略。"""
    return [r[key] for r in rows if _is_num(r.get(key))]


def _rate(rows, nk, dk):
    """仅汇总分子分母同时有效的行；分母为0或缺失返回None。"""
    pairs = [(r[nk], r[dk]) for r in rows if _is_num(r.get(nk)) and _is_num(r.get(dk))]
    den = sum(d for _, d in pairs)
    return sum(n for n, _ in pairs) / den if den > 0 else None


def advice(rows):
    """同配置多次实测→中文诊断；按优先级≤5条，每条≤60字。"""
    rows = [r for r in (rows or []) if isinstance(r, dict)]
    out = []
    # 优先级1：低内存
    rams = _nums(rows, "min_ram")
    if rams and min(rams) < LOW_RAM_MIB:
        out.append(f"最低可用内存{min(rams):.0f}MiB，低于{LOW_RAM_MIB}MiB，内存偏紧")
    # 优先级2：输出错误
    bad = sum(1 for r in rows if r.get("quality") is False)
    if bad:
        out.append(f"{bad}/{len(rows)}次实测输出质量不合格，请人工核查输出")
    # 优先级3：解码波动（仅报告现象）
    tps = _nums(rows, "decode_tps")
    if len(tps) >= 2 and sum(tps) > 0:
        spread = (max(tps) - min(tps)) / (sum(tps) / len(tps))
        if spread > SPREAD_RATIO:
            out.append(f"解码速度波动：{min(tps):.1f}~{max(tps):.1f}tps，极差/均值{spread:.0%}")
    # 优先级4：专家命中率与草稿接受率汇总（分母为0自动跳过）
    parts = []
    hit = _rate(rows, "expert_hits", "expert_requests")
    if hit is not None:
        parts.append(f"专家命中率{hit:.0%}")
    acc = _rate(rows, "accepted", "offered")
    if acc is not None:
        parts.append(f"草稿接受率{acc:.0%}")
    if parts:
        out.append("汇总：" + "，".join(parts))
    # 优先级5：具体复测建议
    out.append("建议同配置再复测3次，记录ttft、可用内存与答案正确性")
    return [s[:60] for s in out[:5]]