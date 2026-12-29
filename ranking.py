"""本地推理优化实验室：候选配置与基线 zenpool 的配对排序模块。

输入为字典序列，每行必须含 profile、trial、input_sha256、limit、effort、
quality、reused、min_ram、decode_tps、ttft_ms；仅用标准库。
"""
import math
from statistics import median

BASE = "zenpool"  # 基线配置名
KEY = ("trial", "input_sha256", "limit", "effort")  # 配对键
NUMS = ("decode_tps", "ttft_ms", "min_ram", "reused")  # 需校验的数值字段
FIELDS = ("profile", "quality") + KEY + NUMS  # 每行必需字段
MIN_TRIALS, MIN_RAM = 3, 3000.0  # 最少轮数、min_ram 下限
MAX_TTFT, MIN_SPEED = 1.05, 1.03  # ttft 比率上限、速度比下限


def _num(value):
    """数值转 float；布尔或非数值返回 None。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _check(rows: list[dict]):
    """校验同一 profile 的全部行，返回 (不合格原因或 None, {配对键: (tps, ttft)})。"""
    missing = sorted({f for r in rows for f in FIELDS if f not in r})
    if missing:
        return "缺少字段: " + ", ".join(missing), None
    table = {}
    for r in rows:
        try:
            key = tuple(r[f] for f in KEY)
            dup = key in table
        except TypeError:  # 配对键含列表等不可哈希值
            return "配对键字段不可哈希", None
        if dup:
            return "存在重复的 (trial,input_sha256,limit,effort)", None
        tps, ttft, ram, reused = (_num(r[f]) for f in NUMS)
        if r.get('evidence_ok',True) is not True:return '运行证据不完整或输出不一致',None
        if r["quality"] is not True:
            return "存在 quality 不为 True 的轮次", None
        if reused != 0:
            return "存在 reused 不为 0 的轮次", None
        if ram is None or not math.isfinite(ram) or not ram >= MIN_RAM:  # NaN 也不满足 >=
            return "存在 min_ram 低于 3000 的轮次", None
        if tps is None or ttft is None or not (0 < tps < math.inf and 0 < ttft < math.inf):
            return "decode_tps 或 ttft_ms 非有限正值", None
        table[key] = (tps, ttft)
    if len({k[0] for k in table}) < MIN_TRIALS:
        return "轮数不足 3", None
    return None, table


def evaluate(rows: list[dict]) -> dict:
    """返回 {"winner": 推荐切换的配置名或 None, "scores": 各 profile 评分}。"""
    groups = {}
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get("profile"), str):
            raise ValueError("每行必须是字典，且 profile 为字符串")
        groups.setdefault(r["profile"], []).append(r)
    checked = {n: _check(rs) for n, rs in groups.items()}
    base_reason, base_table = checked.get(BASE, ("缺少基线 zenpool", None))
    pairs = {}
    entries = []  # (profile, eligible, reason, speedup, ttft 比率中位数)
    for name, (reason, table) in checked.items():
        eligible, speedup, ttft = reason is None, None, None
        if name == BASE and eligible:
            reason, speedup = "合格（基线）", 1.0
        elif eligible and base_reason is not None:
            eligible, reason = False, "无法与基线比较：" + base_reason
        elif eligible and table.keys() != base_table.keys():
            eligible, reason = False, "配对键集合与基线不一致"
        elif eligible:
            speedup = median(table[k][0] / base_table[k][0] for k in base_table)
            ttft = median(table[k][1] / base_table[k][1] for k in base_table)
            pairs[name]=dict(ttft_ratio=ttft,decode_ratios=[table[k][0]/base_table[k][0] for k in base_table],
                             ttft_ratios=[table[k][1]/base_table[k][1] for k in base_table])
            lengths=lambda n:{tuple(r[f] for f in KEY): r.get('output_tokens') for r in groups[n]}
            if lengths(name)!=lengths(BASE):
                eligible,reason=False,'配对输出长度不同，需固定长度复测'
            elif ttft > MAX_TTFT:
                reason = f"合格但不推荐：ttft 比率中位数 {ttft:.3f} > {MAX_TTFT}"
            elif speedup < MIN_SPEED:
                reason = f"合格但不推荐：速度比 {speedup:.3f} < {MIN_SPEED}"
            else:
                if min(pairs[name]['decode_ratios'])<=1:
                    eligible,reason=False,'三轮加速方向不一致'
                else:
                    reason = "合格，建议复测"
        entries.append((name, eligible, reason, speedup, ttft))
    # 合格者按速度比中位数降序（并列按名称），不合格者排在其后
    entries.sort(key=lambda e: (not e[1], -(e[3] or 0.0), e[0]))
    winner = next((e[0] for e in entries
                   if e[1] and e[0] != BASE and e[3] >= MIN_SPEED and e[4] <= MAX_TTFT), None)
    return {"winner": winner, "scores": [
        {"profile": n, "eligible": ok, "reason": why, "speedup": sp, **pairs.get(n,{})} for n, ok, why, sp, _ in entries]}