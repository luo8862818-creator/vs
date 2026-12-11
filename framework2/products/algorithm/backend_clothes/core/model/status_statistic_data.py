# -*- coding: utf-8 -*-
"""
状态统计数据模型
"""
from datetime import datetime
from core.utils.logger import Logger
from core.api.dll_structs import CStatusInfo


class StatusSegment(Logger):
    """状态统计段（单段状态信息的友好封装）"""
    
    def __init__(self, st: int, ed: int, status: int):
        super().__init__(enable_file_log=False)
        self._st = st
        self._ed = ed
        self._status = status
    
    @property
    def st(self) -> int:
        return self._st
    
    @property
    def ed(self) -> int:
        return self._ed
    
    @property
    def status(self) -> int:
        return self._status
    
    @property
    def status_text(self) -> str:
        return '安静' if self._status == 0 else '活跃'
    
    @property
    def st_datetime(self) -> str:
        return datetime.fromtimestamp(self._st / 1000).strftime('%Y-%m-%d %H:%M:%S')
    
    @property
    def ed_datetime(self) -> str:
        return datetime.fromtimestamp(self._ed / 1000).strftime('%Y-%m-%d %H:%M:%S')
    
    @property
    def duration_minutes(self) -> float:
        return (self._ed - self._st) / 60000.0
    
    def __repr__(self) -> str:
        return (f"StatusSegment(st={self._st}, ed={self._ed}, status={self._status}({self.status_text}), "
                f"duration={self.duration_minutes:.1f}min)")


class StatusStatisticData(Logger):
    """
    状态统计数据模型
    
    包含多段状态信息，支持列表访问和汇总统计。
    """
    
    def __init__(self, segments: list = None, enable_plot: bool = True):
        """
        初始化状态统计数据
        
        :param segments: StatusSegment 列表或 ctypes CStatusInfo 数组
        :param enable_plot: 是否自动触发绘图（默认 True）
        """
        super().__init__(log_file="logs/status_statistic_data.log", log_level="DEBUG")
        self._auto_log_disabled = True
        self._segments = []
        if segments:
            for seg in segments:
                if isinstance(seg, StatusSegment):
                    self._segments.append(seg)
                elif hasattr(seg, 'st') and hasattr(seg, 'ed') and hasattr(seg, 'status'):
                    self._segments.append(StatusSegment(
                        int(seg.st), int(seg.ed), int(seg.status)
                    ))
        
        if enable_plot and self._segments:
            try:
                from core.utils.status_statistic_util import StatusStatisticUtil
                util = StatusStatisticUtil()
                util.plot_status(self)
            except Exception as e:
                print(f"[StatusStatisticData] 自动绘图失败: {e}")
    
    @property
    def segments(self) -> list:
        """获取所有状态段列表"""
        return self._segments
    
    @property
    def data(self) -> 'StatusStatisticData':
        """兼容旧接口：返回自身"""
        return self
    
    @property
    def st(self) -> int:
        """第一段开始时间"""
        return self._segments[0].st if self._segments else 0
    
    @property
    def ed(self) -> int:
        """最后一段结束时间"""
        return self._segments[-1].ed if self._segments else 0
    
    @property
    def status(self) -> int:
        """汇总状态（取最长段的状态）"""
        if not self._segments:
            return 0
        longest = max(self._segments, key=lambda s: s.ed - s.st)
        return longest.status
    
    @property
    def status_text(self) -> str:
        return '安静' if self.status == 0 else '活跃'
    
    def show_status_info(self) -> str:
        """生成状态统计摘要文本"""
        if not self._segments:
            return "【状态统计】无数据"
        
        lines = ["【状态统计结果】"]
        lines.append(f"共 {len(self._segments)} 段状态")
        lines.append(f"时间范围: {self.st_datetime} ~ {self.ed_datetime}")
        lines.append(f"总体状态: {self.status_text}")
        lines.append("")
        
        for i, seg in enumerate(self._segments):
            lines.append(f"  段{i+1}: {seg.st_datetime} ~ {seg.ed_datetime} "
                        f"({seg.duration_minutes:.1f}分钟) {seg.status_text}")
        
        return "\n".join(lines)
    
    @property
    def st_datetime(self) -> str:
        return datetime.fromtimestamp(self.st / 1000).strftime('%Y-%m-%d %H:%M:%S') if self._segments else "N/A"
    
    @property
    def ed_datetime(self) -> str:
        return datetime.fromtimestamp(self.ed / 1000).strftime('%Y-%m-%d %H:%M:%S') if self._segments else "N/A"
    
    def get(self, index: int) -> StatusSegment:
        """获取指定索引的状态段"""
        return self._segments[index]
    
    def __len__(self) -> int:
        return len(self._segments)
    
    def __getitem__(self, index: int) -> StatusSegment:
        return self._segments[index]
    
    def __iter__(self):
        return iter(self._segments)
    
    def __repr__(self) -> str:
        return f"StatusStatisticData(segments={len(self._segments)}, status={self.status_text})"