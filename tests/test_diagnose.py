"""diagnose.advice 单元测试：python -m unittest test_diagnose -v"""
import unittest
from diagnose import advice


def row(**kw):
    """构造一条完整实测记录，用例按需覆盖字段。"""
    base = dict(decode_tps=30.0, ttft_ms=120, min_ram=4096, expert_hits=8,
                expert_requests=10, accepted=6, offered=10, quality=True)
    base.update(kw)
    return base


class TestAdvice(unittest.TestCase):
    def check_shape(self, msgs):
        # 通用约束：≤5条、每条≤60字的字符串列表
        self.assertTrue(isinstance(msgs, list) and len(msgs) <= 5)
        self.assertTrue(all(isinstance(m, str) and len(m) <= 60 for m in msgs))

    def test_empty_and_purity(self):
        # 空输入仅返回复测建议；纯函数不修改输入
        rows = [row(), row()]
        before = [dict(r) for r in rows]
        self.assertEqual(len(advice([])), 1)
        self.check_shape(advice(rows))
        self.assertEqual(rows, before)

    def test_all_five_priority(self):
        # 五类问题齐发：按优先级恰好输出5条
        rows = [row(decode_tps=10, min_ram=512, quality=False),
                row(decode_tps=30), row(decode_tps=20)]
        msgs = advice(rows)
        self.check_shape(msgs)
        self.assertEqual(len(msgs), 5)
        for key, msg in zip(("内存", "质量", "波动", "命中率", "复测"), msgs):
            self.assertIn(key, msg)

    def test_rates_summary(self):
        # 按总量汇总：命中率16/20=80%，接受率3/10=30%
        rows = [row(expert_hits=8, expert_requests=10, accepted=1, offered=5),
                row(expert_hits=8, expert_requests=10, accepted=2, offered=5)]
        self.assertTrue(any("80%" in m and "30%" in m for m in advice(rows)))

    def test_zero_denominator(self):
        # 分母为0：不报错且不输出对应比率
        msgs = advice([row(expert_requests=0, offered=0)])
        self.check_shape(msgs)
        self.assertFalse(any("命中率" in m or "接受率" in m for m in msgs))

    def test_missing_and_bad_rows(self):
        # 缺失字段忽略；None/非字典行跳过；quality缺失不算错误
        msgs = advice([None, "x", {}, {"decode_tps": None}, {"quality": True}])
        self.check_shape(msgs)
        self.assertFalse(any("质量" in m for m in msgs))

    def test_thresholds_and_stable(self):
        # 内存恰为4096不提示低内存；解码稳定不提示波动
        msgs = advice([row(min_ram=4096), row(min_ram=4096)])
        self.assertFalse(any("最低" in m for m in msgs))
        self.assertFalse(any("波动" in m for m in msgs))


if __name__ == "__main__":
    unittest.main()