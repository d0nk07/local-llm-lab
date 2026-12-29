import json


def cases():
    """三道答案唯一的短题，提示词同时约束输出结构。"""
    return [
        ("extract", "从“王芳，17岁，住在西安。”中提取姓名和年龄；只输出一个极简 JSON 对象，仅含“姓名”（字符串）和“年龄”（整数）。"),
        ("calc", "计算 19+23-5；只输出一个极简 JSON 对象，仅含“答案”（整数）。"),
        ("sort", "将 9、1、5、1、2、9、5 升序排列并去重；只输出一个极简 JSON 对象，仅含“结果”（整数数组）。"),
    ]


def long_case():
    """长输入探针：约 10K 令牌输入，答案唯一、可机判，且必须读完长文才知道。

    短题（62/48/62 令牌）压不到 verify_q8 在 bell 等待期发出预取的场景，因此另加一道
    长输入题。它不参与 ranking.evaluate：长题会稀释短题的速度比中位数并拉长每批时延，
    由 bench.run 在三道短题之后单独执行（trial=3，带 probe 标记）。

    填充材料由静态词条机械生成（可被 KV/页缓存与压缩利用），**不声称等价于真实长文**；
    结尾十条序列号是均匀随机、互不相同的 6 位串，题面只问序号不泄露数字，
    答案由 verify() 用同一个固定种子重算，模型只有定位到那条序列号才能答对。
    """
    topics = (
        "专家常驻与换入换出", "草稿令牌接受率", "验证批形状", "页缓存与页置换",
        "显存池预算", "批处理调度", "只读提示预取", "层内求和顺序",
        "流式解码间隙", "冷启动与预热", "长上下文分块", "内核网格与步长",
    )
    parts = ["以下是一份本地推理优化实验室的测试记录。请完整阅读，包括每一行，再按末尾要求作答。"]
    for round_index in range(40):
        for index, topic in enumerate(topics):
            # 每行同构但数值与词条组合不同，避免整段被前缀复用。
            parts.append(
                f"第{round_index + 1}轮第{index + 1}条：主题是{topic}；"
                f"观测耗时{(17 + index * 3 + round_index * 2) % 97 + 3}毫秒；"
                f"计数{round_index * 12 + index + 1}；"
                f"结论{('保持不变', '需要复测', '回退到基线', '方向一致')[(round_index + index) % 4]}。"
            )
    parts.append("以下是十条独立的观测序列号，每条由六位数字组成，彼此无关：")
    for index, value in enumerate(_long_values()):
        parts.append(f"序列号{index + 1}：{value}。")
    parts.append("只输出一个极简 JSON 对象，仅含“答案”（整数）：它的值是上面第7条序列号那六位数字。不要输出其他内容。")
    return ("longsum", "\n".join(parts))


def _long_values():
    """十条序列号。固定种子保证各组、各批输入逐字相同（同输入是硬前提）。"""
    import random
    return random.Random(20261228).sample(range(100000, 1000000), 10)


def _object(pairs):
    """在每层对象中检测重复键。"""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("重复键")
        result[key] = value
    return result


def _constant(_):
    raise ValueError("非标准 JSON 数值")


def verify(code, text):
    """仅当字段、类型和值都正确且没有额外正文时返回 True。"""
    if not isinstance(text, str):
        return False
    try:
        data = json.loads(text, object_pairs_hook=_object, parse_constant=_constant)
    except (TypeError, ValueError):
        return False
    if type(data) is not dict:
        return False
    if code == "extract":
        return (set(data) == {"姓名", "年龄"} and type(data["姓名"]) is str
                and data["姓名"] == "王芳" and type(data["年龄"]) is int
                and data["年龄"] == 17)
    if code == "calc":
        # type 而非 isinstance，防止 True 被当成整数 1。
        return (set(data) == {"答案"} and type(data["答案"]) is int
                and data["答案"] == 37)
    if code == "sort":
        values = data.get("结果")
        return (set(data) == {"结果"} and type(values) is list
                and all(type(value) is int for value in values)
                and values == [1, 2, 5, 9])
    if code == "longsum":
        return (set(data) == {"答案"} and type(data["答案"]) is int
                and data["答案"] == _long_values()[6])
    return False