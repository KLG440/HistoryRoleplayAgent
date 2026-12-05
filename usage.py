# -*- coding: utf-8 -*-
"""用量计费（M5）：按 DeepSeek 官方价估算花费 + 每日预算上限
价格（元/百万 tokens，2026-12 官方页）：
  deepseek-flash 高锋：缓存命中 0.04 / 未命中 2 / 输出 8；空闲（半价）：0.02 / 1 / 4
  高峰 = 北京时间 周一至五 9:00-12:00、14:00-18:00（法定节假日除外，近似处理）
用量落盘 data/usage.json，按日期累计。
"""
import datetime
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
USAGE_FILE = DATA_DIR / "usage.json"

# 元 / 百万 tokens（高峰价）
PRICE_PEAK = {"hit": 0.04, "miss": 2.0, "out": 8.0}
OFF_PEAK_RATIO = 0.5


def is_peak(now: datetime.datetime | None = None) -> bool:
    """北京时间工作日高峰时段（近似，不含法定节假日判断）。"""
    now = now or datetime.datetime.now()
    if now.weekday() >= 5:          # 周六周日
        return False
    h = now.hour
    return (9 <= h < 12) or (14 <= h < 18)


def estimate_cost(prompt_tokens: int, completion_tokens: int,
                  cache_hit_tokens: int = 0,
                  peak: bool | None = None) -> float:
    """估算一次调用的花费（元）。"""
    peak = is_peak() if peak is None else peak
    ratio = 1.0 if peak else OFF_PEAK_RATIO
    hit = min(cache_hit_tokens, prompt_tokens)
    miss = prompt_tokens - hit
    cost = (hit * PRICE_PEAK["hit"] + miss * PRICE_PEAK["miss"]
            + completion_tokens * PRICE_PEAK["out"]) / 1_000_000
    return cost * ratio


def _load() -> dict:
    if USAGE_FILE.exists():
        try:
            return json.loads(USAGE_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {}


def add_usage(cost: float) -> None:
    """记录一次调用的花费（按日期累计）。"""
    DATA_DIR.mkdir(exist_ok=True)
    data = _load()
    today = datetime.date.today().isoformat()
    day = data.setdefault(today, {"cost": 0.0, "turns": 0})
    day["cost"] = round(day["cost"] + cost, 6)
    day["turns"] += 1
    USAGE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1),
                          encoding="utf-8")


def today_usage() -> dict:
    today = datetime.date.today().isoformat()
    return _load().get(today, {"cost": 0.0, "turns": 0})


def total_usage() -> dict:
    data = _load()
    return {"cost": round(sum(d["cost"] for d in data.values()), 4),
            "turns": sum(d["turns"] for d in data.values()),
            "days": len(data)}
