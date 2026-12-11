class LieStatus:
    def __init__(self, status_list):
        self.status_list = status_list

    def get_status_text(self, status_code):
        """状态码 -> 中文描述"""
        status_map = {
            0: '不是躺下状态',
            1: '平躺',
            2: '趴着',
            3: '左侧身',
            4: '右侧身'
        }
        return status_map.get(status_code, 'None')

    def get_status_message(self, status_list):
        """
        返回主要识别结果（字符串）
        """
        # 1. 检查无效状态码（超出0~4）
        invalid_codes = [c for c in status_list if c not in range(5)]
        if invalid_codes:
            return "算法检测异常"

        total = len(status_list)
        if total == 0:
            return "未识别出状态"

        # 2. 找出占比 ≥80% 的状态码（取占比最高的一个）
        threshold = 0.8
        dominant_code = None
        max_ratio = 0.0
        for code in range(5):
            cnt = status_list.count(code)
            ratio = cnt / total
            if ratio >= threshold and ratio > max_ratio:
                max_ratio = ratio
                dominant_code = code

        if dominant_code is not None:
            main_status = self.get_status_text(dominant_code)
            return main_status
        else:
            return "未识别出状态"

    def __repr__(self):
        total = len(self.status_list)
        if total == 0:
            return "状态列表为空"

        # 构建占比统计行
        lines = [f"lie_status_list共{total}项"]
        for code in range(5):
            cnt = self.status_list.count(code)
            ratio = cnt / total
            text = self.get_status_text(code)
            lines.append(f"    {text}占比{ratio:.2%}")

        # 获取最终结论
        main_result = self.get_status_message(self.status_list)
        conclusion = f"最终结论: {main_result}"

        lines.append(conclusion)
        return "\n".join(lines)