"""
趋势线检测：上升趋势线（连接 swing low）、下降趋势线（连接 swing high）
最少 3 个有效触点（2 点候选 + 第 3 点验证）才输出
"""
from datetime import datetime
from itertools import combinations

from app.engine.lines.base import LineDetector
from app.engine.utils import (
    find_swing_points, fit_line, line_residuals, price_on_line,
    hash_points, kline_to_timestamp, sensitivity_to_order
)
from app.models import DetectedLine

TOUCH_TOLERANCE = 0.012  # 触点价格允许偏差 1.2%
MAX_RESIDUAL = 0.015     # 线性回归最大允许残差


class TrendlineDetector(LineDetector):
    def detect(self, klines: list[dict], params: dict) -> list[DetectedLine]:
        if len(klines) < 30:
            return []

        sensitivity = params.get("detection_sensitivity", "medium")
        order = sensitivity_to_order(sensitivity)
        swing_lows, swing_highs = find_swing_points(klines, order=order)

        results = []
        results.extend(_detect_trendlines(klines, swing_lows, "trendline_up", price_key="low"))
        results.extend(_detect_trendlines(klines, swing_highs, "trendline_down", price_key="high"))
        return results


def _detect_trendlines(klines: list[dict], swing_indices: list[int],
                        line_type: str, price_key: str) -> list[DetectedLine]:
    results = []
    n = len(swing_indices)
    if n < 3:
        return results

    seen_hashes = set()

    for i, j in combinations(range(n), 2):
        idx_a, idx_b = swing_indices[i], swing_indices[j]
        pa = (float(idx_a), klines[idx_a][price_key])
        pb = (float(idx_b), klines[idx_b][price_key])

        fit = fit_line([pa, pb])
        if fit is None:
            continue
        slope, intercept = fit

        # 对上升趋势线，斜率应 > 0；下降趋势线，斜率应 < 0
        if line_type == "trendline_up" and slope <= 0:
            continue
        if line_type == "trendline_down" and slope >= 0:
            continue

        # 找第 3 个验证触点
        valid_touches = [idx_a, idx_b]
        for k in range(n):
            idx_k = swing_indices[k]
            if idx_k in (idx_a, idx_b):
                continue
            expected = price_on_line(slope, intercept, float(idx_k))
            actual = klines[idx_k][price_key]
            if abs(actual - expected) / expected <= TOUCH_TOLERANCE:
                valid_touches.append(idx_k)

        if len(valid_touches) < 3:
            continue

        valid_touches = sorted(set(valid_touches))

        # 重新拟合所有有效触点，过滤残差过大的
        all_pts = [(float(idx), klines[idx][price_key]) for idx in valid_touches]
        fit2 = fit_line(all_pts)
        if fit2 is None:
            continue
        slope2, intercept2 = fit2
        residuals = line_residuals(all_pts, slope2, intercept2)
        if any(r > MAX_RESIDUAL for r in residuals):
            continue

        # 强度：触点数 + 时间跨度
        span = (valid_touches[-1] - valid_touches[0]) / len(klines)
        strength = round(min(len(valid_touches) / 5, 1.0) * 0.6 + span * 0.4, 3)

        points = [{"time": kline_to_timestamp(klines[idx]), "price": klines[idx][price_key]}
                  for idx in valid_touches]
        ph = hash_points(points)
        if ph in seen_hashes:
            continue
        seen_hashes.add(ph)

        results.append(DetectedLine(
            line_type=line_type,
            points=points,
            params={"slope": slope2, "intercept": intercept2},
            strength=strength,
            points_hash=ph,
            detected_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            expired=False,
        ))

    return results
