"""
斐波那契回撤 / 扩展检测
找出最近显著趋势波段（至少 10% 价格变动，跨度至少 20 根 K 线）
"""
from datetime import datetime

from app.engine.lines.base import LineDetector
from app.engine.utils import find_swing_points, hash_points, kline_to_timestamp, sensitivity_to_order
from app.models import DetectedLine

RETRACE_LEVELS = [0.236, 0.382, 0.5, 0.618, 0.786]
EXTEND_LEVELS = [1.272, 1.618, 2.0, 2.618]
MIN_PRICE_MOVE = 0.10   # 最少 10% 价格变动
MIN_SPAN = 20           # 最少 20 根 K 线


class FibonacciDetector(LineDetector):
    def detect(self, klines: list[dict], params: dict) -> list[DetectedLine]:
        if len(klines) < MIN_SPAN + 10:
            return []

        min_move = float(params.get("fib_min_move", MIN_PRICE_MOVE))
        min_span = int(params.get("fib_min_span", MIN_SPAN))

        sensitivity = params.get("detection_sensitivity", "medium")
        order = sensitivity_to_order(sensitivity)
        swing_lows, swing_highs = find_swing_points(klines, order=order)

        results = []
        results.extend(_find_fib(klines, swing_lows, swing_highs, "up", min_move, min_span))
        results.extend(_find_fib(klines, swing_highs, swing_lows, "down", min_move, min_span))
        return results


def _find_fib(klines, starts, ends, direction, min_move, min_span):
    """从最近的波段起点 + 终点计算斐波那契。"""
    results = []
    n = len(klines)

    # 取最近的 start/end 对
    candidate_starts = starts[-5:] if len(starts) >= 5 else starts
    candidate_ends = ends[-5:] if len(ends) >= 5 else ends

    for s_idx in reversed(candidate_starts):
        for e_idx in reversed(candidate_ends):
            if direction == "up" and e_idx <= s_idx:
                continue
            if direction == "down" and e_idx <= s_idx:
                continue
            if abs(e_idx - s_idx) < min_span:
                continue

            if direction == "up":
                low = klines[s_idx]["low"]
                high = klines[e_idx]["high"]
                if high <= low or (high - low) / low < min_move:
                    continue
                retrace = {str(lvl): round(high - (high - low) * lvl, 8) for lvl in RETRACE_LEVELS}
                extend = {str(lvl): round(high + (high - low) * (lvl - 1), 8) for lvl in EXTEND_LEVELS}
                pt_start = {"time": kline_to_timestamp(klines[s_idx]), "price": low}
                pt_end = {"time": kline_to_timestamp(klines[e_idx]), "price": high}
            else:
                high = klines[s_idx]["high"]
                low = klines[e_idx]["low"]
                if low >= high or (high - low) / high < min_move:
                    continue
                retrace = {str(lvl): round(low + (high - low) * lvl, 8) for lvl in RETRACE_LEVELS}
                extend = {str(lvl): round(low - (high - low) * (lvl - 1), 8) for lvl in EXTEND_LEVELS}
                pt_start = {"time": kline_to_timestamp(klines[s_idx]), "price": high}
                pt_end = {"time": kline_to_timestamp(klines[e_idx]), "price": low}

            points = [pt_start, pt_end]
            ph = hash_points(points)
            span_ratio = abs(e_idx - s_idx) / n

            results.append(DetectedLine(
                line_type="fib_retracement",
                points=points,
                params={"direction": direction, "retracement": retrace, "extension": extend},
                strength=round(min(span_ratio * 2, 1.0), 3),
                points_hash=ph,
                detected_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                expired=False,
            ))
            # 只取最近的一条显著波段
            return results

    return results
