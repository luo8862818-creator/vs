class Status:
    def __init__(self, status_list, is_fall=False, fall_impact_list=None):
        self.status_list = status_list
        self.is_fall = is_fall
        # 每个采样点对应的跌倒冲击力（与 status_list 等长）
        self.fall_impact_list = fall_impact_list or []

    def get_status_text(self, status_code):
        """状态码 -> 中文描述"""
        status_map = {
            0: '安静',
            1: '走路',
            2: '跑步',
            3: '躺下',
            4: '跌倒',
            5: '未知状态',
            6: '疑似跌倒',
            7: '倒立'
        }
        return status_map.get(status_code, 'None')

    def get_status_message(self, status_list, is_fall):
        """
        返回两个信息：
        - 主要识别结果（字符串）
        - 跌倒误报信息（仅非跌倒场景有意义，否则为 None）
        """
        # 1. 检查无效状态码（超出0~7）
        invalid_codes = [c for c in status_list if c not in range(8)]
        if invalid_codes:
            return "算法检测异常", None

        total = len(status_list)
        if total == 0:
            return "未识别出状态", "无跌倒误报" if not is_fall else "未识别出跌倒"

        # 跌倒相关状态码（4=跌倒，6=疑似跌倒）
        fall_codes = {4, 6}

        # 2. 跌倒检测场景
        if is_fall:
            # 只要包含状态码4（跌倒）就算检测出跌倒
            if 4 in status_list:
                return "跌倒", None
            else:
                return "未识别出跌倒", None

        # 3. 非跌倒场景
        # 3.1 检查是否有跌倒误报（出现4或6）
        fall_false_alarm = any(code in fall_codes for code in status_list)
        fall_alarm_msg = "存在跌倒误报" if fall_false_alarm else "无跌倒误报"

        # 3.2 找出占比 ≥80% 的状态码（取占比最高的一个）
        threshold = 0.8
        dominant_code = None
        max_ratio = 0.0
        for code in range(8):
            cnt = status_list.count(code)
            ratio = cnt / total
            if ratio >= threshold and ratio > max_ratio:
                max_ratio = ratio
                dominant_code = code

        if dominant_code is not None:
            main_status = self.get_status_text(dominant_code)
            return main_status, fall_alarm_msg
        else:
            return "未识别出状态", fall_alarm_msg

    def impact_summary(self):
        """返回冲击力统计文本，供 Allure 展示"""
        if not self.fall_impact_list:
            return "冲击力列表为空"
        impacts = [x for x in self.fall_impact_list if x is not None]
        if not impacts:
            return "冲击力列表为空"
        max_impact = max(impacts)
        min_impact = min(impacts)
        # 冲击力 > 0 的采样点（认为是有效冲击）
        positive_points = [(i, v) for i, v in enumerate(impacts) if v > 0]
        lines = [
            f"冲击力采样点数: {len(impacts)}",
            f"最大冲击力: {max_impact}",
            f"最小冲击力: {min_impact}",
            f"有效冲击力(>0)采样点数: {len(positive_points)}",
        ]
        if positive_points:
            lines.append("有效冲击力采样点详情 (索引: 冲击力):")
            for idx, v in positive_points:
                # 对应位置的状态码
                sc = self.status_list[idx] if idx < len(self.status_list) else '?'
                lines.append(f"  采样点#{idx}: 冲击力={v}, 状态={self.get_status_text(sc) if isinstance(sc, int) else sc}")
        return "\n".join(lines)

    def __repr__(self):
        total = len(self.status_list)
        if total == 0:
            return "状态列表为空"

        # 构建占比统计行
        lines = [f"status_list共{total}项"]
        for code in range(8):
            cnt = self.status_list.count(code)
            ratio = cnt / total
            text = self.get_status_text(code)
            lines.append(f"    {text}占比{ratio:.2%}")

        # 获取最终结论
        main_result, fall_info = self.get_status_message(self.status_list, self.is_fall)

        if self.is_fall:
            conclusion = f"最终结论: {main_result}"
        else:
            conclusion = f"最终结论: 主要状态 {main_result}, {fall_info}"

        lines.append(conclusion)

        # 冲击力统计
        if self.fall_impact_list:
            lines.append("--- 跌倒冲击力统计 ---")
            lines.append(self.impact_summary())

        return "\n".join(lines)
