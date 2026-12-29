import unittest

from checks import cases, verify


class ChecksTest(unittest.TestCase):
    def test_cases(self):
        items = cases()
        self.assertEqual(len(items), 3)
        self.assertEqual([x[0] for x in items], ["extract", "calc", "sort"])
        for code, prompt in items:
            self.assertTrue(type(code) is str and type(prompt) is str)
            self.assertIn("只输出一个极简 JSON 对象", prompt)

    def test_valid(self):
        good = [
            ("extract", '{"姓名":"王芳","年龄":17}'),
            ("calc", '{"答案":37}'),
            ("sort", '{"结果":[1,2,5,9]}'),
        ]
        for code, text in good:
            with self.subTest(code=code):
                self.assertTrue(verify(code, text))
        self.assertTrue(verify("calc", ' \n{"答案":37}\t'))

    def test_format(self):
        bad = ["", "null", "[]", '{"答案":37}。', "```json\n{\"答案\":37}\n```",
               '{"答案":37,"答案":37}', '{"答案":37,"额外":0}', '{"答案":NaN}']
        for text in bad:
            self.assertFalse(verify("calc", text))
        self.assertFalse(verify("unknown", "{}"))
        self.assertFalse(verify("calc", None))

    def test_content_and_types(self):
        bad = [
            ("extract", '{"姓名":"王芳"}'),
            ("extract", '{"姓名":"李雷","年龄":17}'),
            ("extract", '{"姓名":"王芳","年龄":18}'),
            ("extract", '{"姓名":"王芳","年龄":17.0}'),
            ("extract", '{"姓名":"王芳","年龄":true}'),
            ("calc", '{"答案":true}'), ("calc", '{"答案":37.0}'),
            ("calc", '{"答案":"37"}'), ("calc", '{"答案":38}'),
            ("sort", '{"结果":[1,2,5,true]}'),
            ("sort", '{"结果":[1,2,5,5,9]}'),
            ("sort", '{"结果":[1,2,9,5]}'),
            ("sort", '{"结果":"1,2,5,9"}'),
            ("sort", '{"结果":[1,2,5,8]}'),
            ("sort", '{"结果":[1,2,5,9],"额外":0}'),
        ]
        for code, text in bad:
            with self.subTest(code=code, text=text):
                self.assertFalse(verify(code, text))


if __name__ == "__main__":
    unittest.main()