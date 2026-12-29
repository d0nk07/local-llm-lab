import json
import tempfile
import unittest
from pathlib import Path
from history import history


def item(trial=3, profile="zenpool", **changes):
    """构造一条满足约定条件的合成记录。"""
    record = dict(profile=profile, phase="run", trial=trial, context=102400, effort="high",
                  prompt=16384, output=1024, reuse=0, answer_chars=20, tps=30.0, first_answer_s=2.0)
    record.update(changes)
    return record


class HistoryTest(unittest.TestCase):
    def write(self, folder, name, records):
        """把记录写为 JSONL，并用字符串模拟无法解析的坏行。"""
        with (folder / name).open("w", encoding="utf-8") as stream:
            for record in records:
                stream.write(record if isinstance(record, str) else json.dumps(record) + "\n")

    def test_latest_filter_average_and_pairing(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            self.write(folder, "ab-zenpool-1.jsonl", [item(tps=1.0)])
            self.write(folder, "ab-pool-9.jsonl", [item(profile="pool", tps=99.0)])
            self.write(folder, "ab-zenpool-2.jsonl", [
                "{坏行\n", item(tps=40.0), item(4, tps=20.0, first_answer_s=4.0),
                item(5, phase="warmup"), item(trial="6"), item(7, context=1),
                item(8, answer_chars=0), item(9, tps=0), item(10, first_answer_s=0),
                item(11), item(11), item(2), item(13),
            ])
            self.write(folder, "ab-pool-10.jsonl", [
                item(3, "pool", tps=20.0, first_answer_s=4.0), item(4, "pool", tps=10.0, first_answer_s=2.0),
            ])
            rows, notes = history(folder)
            self.assertEqual(rows, [["zenpool", "2", "30.00", "3.00", "未核验", "历史16K"],
                                    ["pool", "2", "15.00", "3.00", "未核验", "历史16K"]])
            self.assertIn("配对 2 组（3,4）", notes[0])
            self.assertIn("提升 100.00%", notes[1])
            self.assertIn("正文等待下降 0.00%", notes[1])
            self.assertIn("局限", notes[2])

    def test_no_pair_does_not_claim_improvement(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            self.write(folder, "ab-zenpool-1.jsonl", [item(3)])
            self.write(folder, "ab-pool-1.jsonl", [item(4, "pool")])
            rows, notes = history(folder)
            self.assertEqual([row[1] for row in rows], ["1", "1"])
            self.assertIn("无法计算", notes[0])
            self.assertIn("不足以支持提升结论", notes[0])

if __name__ == "__main__":
    unittest.main()