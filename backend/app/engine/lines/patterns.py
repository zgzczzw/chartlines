"""
经典形态识别：头肩顶/底、双顶/双底、三角形、楔形、旗形
"""
from datetime import datetime
from itertools import combinations

from app.engine.lines.base import PatternDetector
from app.engine.utils import find_swing_points, hash_points, kline_to_timestamp, sensitivity_to_order
from app.models import DetectedPattern


class PatternRecognizer(PatternDetector):
    def detect(self, klines: list[dict], params: dict) -> list[DetectedPattern]:
        if len(klines) < 50:
            return []

        sensitivity = params.get("detection_sensitivity", "medium")
        order = sensitivity_to_order(sensitivity)
        swing_lows, swing_highs = find_swing_points(klines, order=order)

        results = []
        results.extend(_detect_head_shoulders(klines, swing_highs, "head_shoulders"))
        results.extend(_detect_head_shoulders(klines, swing_lows, "head_shoulders_inv"))
        results.extend(_detect_double(klines, swing_highs, "double_top"))
        results.extend(_detect_double(klines, swing_lows, "double_bottom"))
        results.extend(_detect_triangle(klines, swing_lows, swing_highs))
        results.extend(_detect_wedge(klines, swing_lows, swing_highs))
        return results


# ── 头肩顶 / 头肩底 ──────────────────────────────────────────────────────

def _detect_head_shoulders(klines, swing_indices, pattern_type):
    results = []
    price_key = "high" if pattern_type == "head_shoulders" else "low"
    n = len(swing_indices)
    if n < 5:
        return results

    for i in range(n - 4):
        ls, h, rs = swing_indices[i], swing_indices[i + 2], swing_indices[i + 4]
        ls_price = klines[ls][price_key]
        h_price = klines[h][price_key]
        rs_price = klines[rs][price_key]

        if pattern_type == "head_shoulders":
            # 头部最高，左右肩相近
            if not (h_price > ls_price and h_price > rs_price):
                continue
            shoulder_diff = abs(ls_price - rs_price) / ls_price
        else:
            # 头部最低，左右肩相近
            if not (h_price < ls_price and h_price < rs_price):
                continue
            shoulder_diff = abs(ls_price - rs_price) / ls_price

        if shoulder_diff > 0.03:  # 左右肩误差 < 3%
            continue

        # 颈线：连接左肩之后低点与右肩之前低点
        if pattern_type == "head_shoulders":
            neck_key = "low"
        else:
            neck_key = "high"

        neck_indices = [j for j in range(ls + 1, rs) if j != h]
        if len(neck_indices) < 2:
            continue
        neck_price = sum(klines[j][neck_key] for j in neck_indices) / len(neck_indices)

        # 量度目标：颈线 ± (头部到颈线的距离)
        head_to_neck = abs(h_price - neck_price)
        if pattern_type == "head_shoulders":
            target_price = neck_price - head_to_neck
        else:
            target_price = neck_price + head_to_neck

        confidence = _hs_confidence(ls_price, h_price, rs_price, neck_price, pattern_type)
        if confidence < 0.4:
            continue

        points = [
            {"time": kline_to_timestamp(klines[ls]), "price": ls_price, "label": "left_shoulder"},
            {"time": kline_to_timestamp(klines[h]), "price": h_price, "label": "head"},
            {"time": kline_to_timestamp(klines[rs]), "price": rs_price, "label": "right_shoulder"},
            {"time": kline_to_timestamp(klines[neck_indices[0]]), "price": neck_price, "label": "neckline"},
        ]
        results.append(DetectedPattern(
            pattern_type=pattern_type,
            points=points,
            target_price=target_price,
            confidence=confidence,
            status="forming",
            detected_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        ))

    return results


def _hs_confidence(ls, head, rs, neck, pattern_type):
    shoulder_sym = 1 - abs(ls - rs) / max(ls, rs)
    if pattern_type == "head_shoulders":
        head_prominence = min((head - max(ls, rs)) / head, 1.0)
    else:
        head_prominence = min((min(ls, rs) - head) / min(ls, rs), 1.0)
    return round((shoulder_sym * 0.5 + head_prominence * 0.5), 3)


# ── 双顶 / 双底 ──────────────────────────────────────────────────────────

def _detect_double(klines, swing_indices, pattern_type):
    results = []
    price_key = "high" if pattern_type == "double_top" else "low"
    n = len(swing_indices)

    for i in range(n - 2):
        a, b = swing_indices[i], swing_indices[i + 2]
        pa, pb = klines[a][price_key], klines[b][price_key]

        if abs(pa - pb) / pa > 0.025:  # 两顶/底价格误差 < 2.5%
            continue
        if b - a < 10:  # 间隔至少 10 根 K 线
            continue

        # 中间回撤
        mid_range = klines[swing_indices[i + 1]]
        if pattern_type == "double_top":
            mid_price = mid_range["low"]
            pullback = (pa - mid_price) / pa
            target_price = mid_price - (pa - mid_price)
        else:
            mid_price = mid_range["high"]
            pullback = (mid_price - pa) / pa
            target_price = mid_price + (mid_price - pa)

        if pullback < 0.03:  # 回撤至少 3%
            continue

        confidence = round(min(pullback * 5, 1.0) * 0.6 + (1 - abs(pa - pb) / pa * 20) * 0.4, 3)
        if confidence < 0.4:
            continue

        points = [
            {"time": kline_to_timestamp(klines[a]), "price": pa, "label": "top1" if "top" in pattern_type else "bottom1"},
            {"time": kline_to_timestamp(klines[swing_indices[i + 1]]), "price": mid_price, "label": "middle"},
            {"time": kline_to_timestamp(klines[b]), "price": pb, "label": "top2" if "top" in pattern_type else "bottom2"},
        ]
        results.append(DetectedPattern(
            pattern_type=pattern_type,
            points=points,
            target_price=target_price,
            confidence=confidence,
            status="forming",
            detected_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        ))

    return results


# ── 三角形 ────────────────────────────────────────────────────────────────

def _detect_triangle(klines, swing_lows, swing_highs):
    results = []
    min_swings = 4

    if len(swing_lows) < min_swings or len(swing_highs) < min_swings:
        return results

    recent_lows = swing_lows[-6:]
    recent_highs = swing_highs[-6:]

    # 检查高点是否递降
    high_prices = [klines[i]["high"] for i in recent_highs]
    low_prices = [klines[i]["low"] for i in recent_lows]

    high_descending = all(high_prices[j] < high_prices[j - 1] for j in range(1, len(high_prices)))
    low_ascending = all(low_prices[j] > low_prices[j - 1] for j in range(1, len(low_prices)))
    high_flat = max(high_prices) / min(high_prices) - 1 < 0.015 if high_prices else False
    low_flat = max(low_prices) / min(low_prices) - 1 < 0.015 if low_prices else False

    pts_high = [{"time": kline_to_timestamp(klines[i]), "price": klines[i]["high"]} for i in recent_highs]
    pts_low = [{"time": kline_to_timestamp(klines[i]), "price": klines[i]["low"]} for i in recent_lows]

    if high_descending and low_ascending:
        results.append(DetectedPattern(
            pattern_type="triangle_sym",
            points=pts_high + pts_low,
            confidence=0.65,
            status="forming",
            detected_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        ))
    elif high_flat and low_ascending:
        results.append(DetectedPattern(
            pattern_type="triangle_asc",
            points=pts_high + pts_low,
            confidence=0.70,
            status="forming",
            detected_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        ))
    elif high_descending and low_flat:
        results.append(DetectedPattern(
            pattern_type="triangle_desc",
            points=pts_high + pts_low,
            confidence=0.70,
            status="forming",
            detected_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        ))

    return results


# ── 楔形 ──────────────────────────────────────────────────────────────────

def _detect_wedge(klines, swing_lows, swing_highs):
    results = []
    if len(swing_lows) < 3 or len(swing_highs) < 3:
        return results

    recent_lows = swing_lows[-4:]
    recent_highs = swing_highs[-4:]

    high_prices = [klines[i]["high"] for i in recent_highs]
    low_prices = [klines[i]["low"] for i in recent_lows]

    high_ascending = all(high_prices[j] > high_prices[j - 1] for j in range(1, len(high_prices)))
    low_ascending = all(low_prices[j] > low_prices[j - 1] for j in range(1, len(low_prices)))
    high_descending = all(high_prices[j] < high_prices[j - 1] for j in range(1, len(high_prices)))
    low_descending = all(low_prices[j] < low_prices[j - 1] for j in range(1, len(low_prices)))

    pts = [{"time": kline_to_timestamp(klines[i]), "price": klines[i]["high"]} for i in recent_highs] + \
          [{"time": kline_to_timestamp(klines[i]), "price": klines[i]["low"]} for i in recent_lows]

    if high_ascending and low_ascending:
        # 上升楔形：两边同向收敛（高点涨幅小于低点涨幅）
        high_rate = (high_prices[-1] - high_prices[0]) / high_prices[0]
        low_rate = (low_prices[-1] - low_prices[0]) / low_prices[0]
        if low_rate > high_rate > 0:
            results.append(DetectedPattern(
                pattern_type="wedge_up",
                points=pts,
                confidence=0.60,
                status="forming",
                detected_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            ))
    elif high_descending and low_descending:
        high_rate = (high_prices[0] - high_prices[-1]) / high_prices[0]
        low_rate = (low_prices[0] - low_prices[-1]) / low_prices[0]
        if high_rate > low_rate > 0:
            results.append(DetectedPattern(
                pattern_type="wedge_down",
                points=pts,
                confidence=0.60,
                status="forming",
                detected_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            ))

    return results
