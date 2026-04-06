from abc import ABC, abstractmethod
from app.models import DetectedLine, DetectedPattern


class LineDetector(ABC):
    @abstractmethod
    def detect(self, klines: list[dict], params: dict) -> list[DetectedLine]:
        """检测线形，返回 DetectedLine 列表（未持久化）。"""
        ...


class PatternDetector(ABC):
    @abstractmethod
    def detect(self, klines: list[dict], params: dict) -> list[DetectedPattern]:
        """检测形态，返回 DetectedPattern 列表（未持久化）。"""
        ...
