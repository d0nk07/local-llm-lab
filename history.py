"""本地推理 A/B 历史日志汇总。"""
import json, math
import re
from pathlib import Path

_FIELDS = ("context", "effort", "prompt", "output", "reuse", "answer_chars", "tps", "first_answer_s")


def _valid(item, profile):
    """保留指定配置、非预热且指标完整的第 3 至 12 轮。"""
    if not isinstance(item, dict) or item.get("profile") != profile or item.get("phase") == "warmup":
        return False
    trial = item.get("trial")
    if isinstance(trial, bool) or not isinstance(trial, int) or not 3 <= trial <= 12:
        return False
    expected = (102400, "high", 16384, 1024, 0)
    if any(key not in item for key in _FIELDS) or tuple(item[key] for key in _FIELDS[:5]) != expected:
        return False
    return all(isinstance(item[key], (int, float)) and not isinstance(item[key], bool) and math.isfinite(item[key]) and item[key] > 0
               for key in _FIELDS[5:])


def history(folder):
    """读取 folder 下两种配置各自编号最大的日志，返回汇总行与文字说明。"""
    folder = Path(folder)
    selected = {}
    for name, pattern in (("zenpool", "ab-zenpool"), ("pool", "ab-pool")):
        files = [(int(match.group(1)), path) for path in folder.glob(pattern + "-*.jsonl")
                 if path.is_file() and (match := re.fullmatch(pattern + r"-(\d+)\.jsonl", path.name))]
        if files:
            path = max(files)[1]
            trials = {}
            with path.open(encoding="utf-8-sig", errors="replace") as stream:
                for line in stream:
                    try:
                        item = json.loads(line)
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        continue
                    if _valid(item, name):
                        trials.setdefault(item["trial"], []).append(item)
            selected[name] = {trial: items[0] for trial, items in trials.items() if len(items) == 1}
    rows = []
    for name, items in selected.items():
        count = len(items)
        if not count: continue
        speed = sum(item["tps"] for item in items.values()) / count
        wait = sum(item["first_answer_s"] for item in items.values()) / count
        rows.append([name, str(count), f"{speed:.2f}", f"{wait:.2f}", "未核验", "历史16K"])
    common = sorted(set(selected.get("zenpool", {})) & set(selected.get("pool", {})))
    notes = []
    if common:
        zen = [selected["zenpool"][trial] for trial in common]
        pool = [selected["pool"][trial] for trial in common]
        zen_speed = sum(item["tps"] for item in zen) / len(common)
        pool_speed = sum(item["tps"] for item in pool) / len(common)
        zen_wait = sum(item["first_answer_s"] for item in zen) / len(common)
        pool_wait = sum(item["first_answer_s"] for item in pool) / len(common)
        notes.extend([
            f"相同 trial 配对 {len(common)} 组（{','.join(map(str, common))}）。",
            f"配对均值：zenpool 生成速度相对 pool 提升 {(zen_speed / pool_speed - 1) * 100:.2f}%，正文等待下降 {(1 - zen_wait / pool_wait) * 100:.2f}%。",
            "局限：仅比较共同有效轮次的均值，样本可能较少，未核验显著性、稳定性及答案质量，不能据此作普遍结论。",
        ])
    else:
        notes.append("两个配置没有相同 trial 的有效配对，无法计算配对均值提升；现有数据不足以支持提升结论。")
    return rows, notes