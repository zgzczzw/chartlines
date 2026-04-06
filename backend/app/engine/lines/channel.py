"""
通道线检测：先找趋势线，再找平行的另一侧边界
上升通道：低点趋势线 + 平行高点线
下降通道：高点趋势线 + 平行低点线
"""
from datetime import datetime

from app.engine.lines.base import LineDetector
from app.engine.lines.trendline import TrendlineDetector
from app.engine.utils import (
    find_swing_points, price_on_line, hash_points, kline_to_timestamp, sensitivity_to_order
)
from app.models import DetectedLine

PARALLEL_TOLERANCE = 0.05   # 斜率相对误差 5% 内视为平行
TOUCH_TOLERANCE = 0.015


class ChannelDetector(LineDetector):
    def detect(self, klines: list[dict], params: dict) -> list[DetectedLine]:
        if len(klines) < 40:
            return []

        sensitivity = params.get("detection_sensitivity", "medium")
        order = sensitivity_to_order(sensitivity)
        swing_lows, swing_highs = find_swing_points(klines, order=order)

        # 先获取趋势线
        trendlines = TrendlineDetector().detect(klines, params)

        results = []
        for tl in trendlines:
            slope = tl.params.get("slope", 0)
            intercept = tl.params.get("intercept", 0)
            line_type = tl.line_type

            if line_type == "trendline_up":
                # 上升通道：在高点中找平行上轨
                opposite_indices = swing_highs
                price_key = "high"
                channel_type = "channel_up"
            else:
                # 下降通道：在低点中找平行下轨
                opposite_indices = swing_lows
                price_key = "low"
                channel_type = "channel_down"

            # 找接近平行线的高/低点
            touches = []
            for idx in opposite_indices:
                expected = price_on_line(slope, intercept, float(idx))
                actual = klines[idx][price_key]
                # 偏移量应一致（平行线）
                offset = actual - expected
                touches.append((idx, offset))

            if len(touches) < 2:
                continue

            # 聚类偏移量，找出构成平行线的触点
            offsets = [t[1] for t in touches]
            mean_offset = sorted(offsets)[len(offsets) // 2]  # 中位数
            valid = [(idx, off) for idx, off in touches if abs(off - mean_offset) / abs(mean_offset + 1e-8) <= PARALLEL_TOLERANCE]
            if len(valid) < 2:
                continue

            valid_indices = sorted([v[0] for v in valid])
            channel_points = [{"time": kline_to_timestamp(klines[idx]), "price": klines[idx][price_key]}
                               for idx in valid_indices]
            ph = hash_points(channel_points)
            span = (valid_indices[-1] - valid_indices[0]) / len(klines)
            strength = round(min(len(valid_indices) / 4, 1.0) * 0.6 + span * 0.4, 3)

            results.append(DetectedLine(
                line_type=channel_type,
                points=tl.points,   # 下轨（趋势线触点）
                params={
                    "slope": slope,
                    "intercept": intercept,
                    "channel_offset": mean_offset,
                    "rail1": tl.points,           # 主轨（下轨/上轨）
                    "rail2": channel_points,       # 对轨（上轨/下轨）
                },
                strength=strength,
                points_hash=ph,
                detected_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                expired=False,
            ))

        return results
