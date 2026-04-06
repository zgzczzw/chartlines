"""
分析引擎基础工具函数
"""
import hashlib
import json
import math
from typing import Optional

import numpy as np


def find_swing_points(klines: list[dict], order: int = 5) -> tuple[list[int], list[int]]:
    """
    找局部极值点。
    返回 (swing_lows, swing_highs) — 均为 klines 索引列表。
    order: 前后各比较 order 根 K 线
    """
    highs = np.array([k["high"] for k in klines])
    lows = np.array([k["low"] for k in klines])
    n = len(klines)

    swing_lows = []
    swing_highs = []
    for i in range(order, n - order):
        if lows[i] == min(lows[max(0, i - order): i + order + 1]):
            swing_lows.append(i)
        if highs[i] == max(highs[max(0, i - order): i + order + 1]):
            swing_highs.append(i)

    return swing_lows, swing_highs


def cluster_prices(prices: list[float], tolerance: float = 0.005) -> list[list[float]]:
    """
    对价格列表聚类，tolerance 为相对误差（默认 0.5%）。
    返回聚类后的分组列表。
    """
    if not prices:
        return []
    sorted_prices = sorted(prices)
    clusters: list[list[float]] = [[sorted_prices[0]]]
    for p in sorted_prices[1:]:
        if abs(p - clusters[-1][-1]) / clusters[-1][-1] <= tolerance:
            clusters[-1].append(p)
        else:
            clusters.append([p])
    return clusters


def fit_line(points: list[tuple[float, float]]) -> Optional[tuple[float, float]]:
    """
    最小二乘法拟合直线。points 为 (x, y) 列表。
    返回 (slope, intercept) 或 None（点数不足时）。
    """
    if len(points) < 2:
        return None
    xs = np.array([p[0] for p in points], dtype=float)
    ys = np.array([p[1] for p in points], dtype=float)
    # 归一化 x 坐标避免数值问题
    xs_norm = xs - xs[0]
    if xs_norm[-1] == 0:
        return None
    A = np.vstack([xs_norm, np.ones(len(xs_norm))]).T
    slope, intercept_norm = np.linalg.lstsq(A, ys, rcond=None)[0]
    intercept = intercept_norm - slope * xs[0]
    return float(slope), float(intercept)


def line_residuals(points: list[tuple[float, float]], slope: float, intercept: float) -> list[float]:
    """计算各点到直线的残差（绝对偏差 / y 值）。"""
    return [abs(y - (slope * x + intercept)) / y for x, y in points if y != 0]


def price_on_line(slope: float, intercept: float, x: float) -> float:
    return slope * x + intercept


def hash_points(points: list[dict], precision: float = 0.001) -> str:
    """
    对关键点坐标计算哈希，用于 upsert 去重。
    price 四舍五入到 precision 精度后计算。
    """
    rounded = [
        {"time": p.get("time", 0), "price": round(p.get("price", 0) * (1 / precision)) * precision}
        for p in points
    ]
    return hashlib.md5(json.dumps(rounded, sort_keys=True).encode()).hexdigest()[:16]


def kline_to_timestamp(kline: dict) -> int:
    """将 kline 的 open_time 转为 unix 时间戳（秒）。"""
    from datetime import datetime, timezone
    ot = kline["open_time"]
    if isinstance(ot, datetime):
        return int(ot.replace(tzinfo=timezone.utc).timestamp())
    return int(ot)


def sensitivity_to_order(sensitivity: str) -> int:
    """将灵敏度设置转换为 swing point order 参数。"""
    return {"low": 8, "medium": 5, "high": 3}.get(sensitivity, 5)
