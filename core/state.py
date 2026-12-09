"""任务模型：一个队列条目 + 对外视图。"""
import os
from dataclasses import dataclass


@dataclass
class Task:
    uid: int
    blend: str
    out: str
    status: str = "pending"     # pending / rendering / failed
    progress: float = 0.0
    frame: int = 0
    total_frames: int = 0

    @property
    def name(self):
        return os.path.splitext(os.path.basename(self.blend))[0]

    @property
    def folder(self):
        return os.path.dirname(self.blend)
