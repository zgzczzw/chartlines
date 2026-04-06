"""
水平支撑线 / 阻力线检测
"""
from datetime import datetime

from app.engine.lines.base import LineDetector
from app.engine.utils import find_swing_points, cluster_prices, hash_points, kline_to_timestamp, sensitivity_to_order
from app.models import DetectedLine


class SupportResistanceDetector(LineDetector):
    def detect(self, klines: list[dict], params: dict) -> list[DetectedLine]:
        if len(klines) < 20:
            return []

        sensitivity = params.get("detection_sensitivity", "medium")
        order = sensitivity_to_order(sensitivity)
        swing_lows, swing_highs = find_swing_points(klines, order=order)

        results = []
        # 支撑线：聚类 swing low 价格
        support_prices = [klines[i]["low"] for i in swing_lows]
        for cluster in cluster_prices(support_prices, tolerance=0.008):
            if len(cluster) < 2:
                continue
            # 找出属于该聚类的所有触点
            center = sum(cluster) / len(cluster)
            touch_indices = [i for i in swing_lows if abs(klines[i]["low"] - center) / center <= 0.008]
            if len(touch_indices) < 2:
                continue
            strength = _calc_strength(touch_indices, len(klines))
            points = [{"time": kline_to_timestamp(klines[i]), "price": klines[i]["low"]} for i in touch_indices]
            results.append(DetectedLine(
                line_type="support",
                points=points,
                params={"price": center},
                strength=strength,
                points_hash=hash_points(points),
                detected_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                expired=False,
            ))

        # 阻力线：聚类 swing high 价格
        resistance_prices = [klines[i]["high"] for i in swing_highs]
        for cluster in cluster_prices(resistance_prices, tolerance=0.008):
            if len(cluster) < 2:
                continue
            center = sum(cluster) / len(cluster)
            touch_indices = [i for i in swing_highs if abs(klines[i]["high"] - center) / center <= 0.008]
            if len(touch_indices) < 2:
                continue
            strength = _calc_strength(touch_indices, len(klines))
            points = [{"time": kline_to_timestamp(klines[i]), "price": klines[i]["high"]} for i in touch_indices]
            results.append(DetectedLine(
                line_type="resistance",
                points=points,
                params={"price": center},
                strength=strength,
                points_hash=hash_points(points),
                detected_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                expired=False,
            ))

        return results


def _calc_strength(indices: list[int], total: int) -> float:
    """触点数 × 时间跨度权重，归一化到 0~1。"""
    touch_score = min(len(indices) / 6, 1.0)
    span = (max(indices) - min(indices)) / total if total > 0 else 0
    return round(touch_score * 0.6 + span * 0.4, 3)
