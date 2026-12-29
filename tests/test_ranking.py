"""ranking.py 的 unittest 测试：python -m unittest test_ranking"""
import math
import unittest

from ranking import evaluate


def make(profile, tps=(100.0, 100.0, 100.0), ttft=100.0, **over):
    """生成某 profile 的记录；tps 为每轮 decode_tps，over 覆盖首轮字段。"""
    rows = [{"profile": profile, "trial": i + 1, "input_sha256": "sha", "limit": 512,
             "effort": "medium", "quality": True, "reused": 0, "min_ram": 4096,
             "decode_tps": v, "ttft_ms": ttft} for i, v in enumerate(tps)]
    rows[0].update(over)
    return rows


class EvaluateTest(unittest.TestCase):
    def run_eval(self, *parts):
        """合并各 profile 记录并求值，返回 (winner, {profile: 评分项})。"""
        out = evaluate([r for p in parts for r in p])
        return out["winner"], {s["profile"]: s for s in out["scores"]}

    def test_最快且达标者胜出(self):
        winner, sc = self.run_eval(make("zenpool"), make("fast", tps=(150.0,) * 3),
                                   make("mild", tps=(110.0,) * 3))
        self.assertEqual(winner, "fast")
        self.assertEqual(list(sc), ["fast", "mild", "zenpool"])  # 按速度比降序
        self.assertAlmostEqual(sc["mild"]["speedup"], 1.1)
        self.assertEqual(sc["zenpool"]["speedup"], 1.0)  # 基线自身也合格
        self.assertTrue(all(s["eligible"] for s in sc.values()))

    def test_ttft超限不推荐(self):
        winner, sc = self.run_eval(make("zenpool"), make("laggy", tps=(200.0,) * 3, ttft=120.0),
                                   make("ok", tps=(140.0,) * 3))
        self.assertEqual(winner, "ok")  # 排第一的 laggy 被 ttft 门槛拦下，顺延到下一名
        self.assertTrue(sc["laggy"]["eligible"])
        self.assertIn("ttft", sc["laggy"]["reason"])

    def test_速度比不足不推荐(self):
        winner, sc = self.run_eval(make("zenpool"), make("flat", tps=(102.0,) * 3))
        self.assertIsNone(winner)
        self.assertIn("速度比", sc["flat"]["reason"])

    def test_中位数而非均值(self):
        winner, sc = self.run_eval(make("zenpool"), make("spike", tps=(100.0, 100.0, 300.0)),
                                   make("steady", tps=(120.0,) * 3))
        self.assertEqual(winner, "steady")  # 离群轮 3 倍，均值 1.67 但中位数 1.0
        self.assertAlmostEqual(sc["spike"]["speedup"], 1.0)

    def test_不合格者保留理由(self):
        bad = make("bad")
        del bad[0]["effort"]
        cases = [("dup", make("dup") + make("dup")[:1], "重复"), ("few", make("few", tps=(100.0,) * 2), "轮数"),
                 ("diff", make("diff", limit=1024), "不一致"), ("bad", bad, "effort"),
                 ("q", make("q", quality=False), "quality"), ("r", make("r", reused=1), "reused"),
                 ("m", make("m", min_ram=2999), "min_ram"),
                 ("nan", make("nan", decode_tps=math.nan), "有限"), ("inf", make("inf", ttft_ms=math.inf), "有限")]
        for name, rows, word in cases:
            with self.subTest(name):
                winner, sc = self.run_eval(make("zenpool"), rows)
                self.assertIsNone(winner)
                self.assertFalse(sc[name]["eligible"])
                self.assertIsNone(sc[name]["speedup"])
                self.assertIn(word, sc[name]["reason"])

    def test_基线缺失或不合格(self):
        winner, sc = self.run_eval(make("solo"))
        self.assertIsNone(winner)
        self.assertIn("缺少基线", sc["solo"]["reason"])
        winner, sc = self.run_eval(make("zenpool", quality=False), make("fast", tps=(150.0,) * 3))
        self.assertIsNone(winner)
        self.assertIn("quality", sc["zenpool"]["reason"])
        self.assertIn("无法与基线比较", sc["fast"]["reason"])

    def test_行格式错误抛异常(self):
        with self.assertRaises(ValueError):
            evaluate([{"trial": 1}])


if __name__ == "__main__":
    unittest.main()

class ReviewTests(unittest.TestCase):
    def test_noisy(self):
        self.assertIsNone(evaluate(make("zenpool")+make("fast", tps=(120,95,125)))["winner"])
    def test_delay(self):
        self.assertIsNone(evaluate(make("zenpool")+make("fast", tps=(104,)*3, ttft=114))["winner"])
    def test_mismatch(self):
        self.assertIsNone(evaluate(make("zenpool",output_tokens=100)+make("fast", tps=(120,)*3,output_tokens=80))["winner"])