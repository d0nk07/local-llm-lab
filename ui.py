# -*- coding: utf-8 -*-
"""推理实验室 · 深色中文仪表盘（Python 3.12 标准库 tkinter）。

只暴露 build(root, action)：在传入的根窗口上搭建界面并返回 render(data)；
不创建根窗口、不做线程/轮询，全部状态由外部在主线程调用 render 驱动。
"""
import tkinter as tk
from tkinter import ttk

BG, PANEL, LINE = "#0b1117", "#131c26", "#223140"   # 背景 / 面板 / 描边
FG, MUTED = "#e9f2f2", "#7e93a3"                    # 主文字 / 次要文字
ACC, ACC_DK = "#2dd4bf", "#134e4a"                  # 青绿强调 / 深青底
WARN, BAD = "#f0b35e", "#ef6a6a"                    # 忙碌 / 告警
FONT = "Microsoft YaHei UI"                         # 中文友好字体


def build(root, action):
    """构建界面；action 接收 refresh/quick/compare/stop/export 之一。"""
    root.title("推理实验室")
    root.geometry("1050x720")
    root.minsize(880, 580)
    root.configure(bg=BG)
    st = ttk.Style(root)
    st.theme_use("clam")                            # clam 主题便于深色定制
    st.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                 foreground=FG, rowheight=30, borderwidth=0, font=(FONT, 10))
    st.configure("Treeview.Heading", background=LINE, foreground=ACC,
                 font=(FONT, 10, "bold"), borderwidth=0, relief="flat", padding=6)
    st.map("Treeview", background=[("selected", ACC_DK)], foreground=[("selected", FG)])
    st.configure("Dark.Vertical.TScrollbar", background=LINE, troughcolor=BG,
                 bordercolor=BG, arrowcolor=MUTED, relief="flat", width=10)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(3, weight=3)                  # 表格区随窗口伸缩
    root.rowconfigure(4, weight=2)                  # 诊断区随窗口伸缩
    # —— 顶部：标题 + 模型徽标 + 状态灯 ——
    head = tk.Frame(root, bg=BG)
    head.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 6))
    head.columnconfigure(1, weight=1)
    tk.Label(head, text="推理实验室", bg=BG, fg=FG,
             font=(FONT, 20, "bold")).grid(row=0, column=0)
    tk.Label(head, text=" Qwen4 · 100K ", bg=ACC_DK, fg=ACC, font=(FONT, 10, "bold"),
             padx=8, pady=3).grid(row=0, column=1, sticky="w", padx=12)
    dot = tk.Canvas(head, width=12, height=12, bg=BG, highlightthickness=0)
    dot.grid(row=0, column=2, padx=(0, 6))
    dot_id = dot.create_oval(2, 2, 11, 11, fill=MUTED, outline="")
    status_var = tk.StringVar(value="等待初始化…")
    tk.Label(head, textvariable=status_var, wraplength=510, justify="right", bg=BG, fg=MUTED,
             font=(FONT, 10)).grid(row=0, column=3)
    # —— 工具栏：九个动作按钮 ——
    bar = tk.Frame(root, bg=BG)
    bar.grid(row=1, column=0, sticky="ew", padx=18, pady=6)
    btns = {}
    for i, (key, label, primary) in enumerate((
            ("refresh", "刷新", False), ("quick", "单组短测", True),
            ("compare", "双组对比", True), ("search", "三组寻优", True), ("tune", "参数对比", True), ("coop", "协同对比", True), ("stop", "停止", False),
            ("export", "导出报告", False), ("cancel", "取消空闲测试", False))):
        b = tk.Button(bar, text=label, command=lambda k=key: action(k),
                      font=(FONT, 10, "bold") if primary else (FONT, 10),
                      bg=ACC if primary else LINE, fg="#06231f" if primary else FG,
                      activebackground="#5eead4" if primary else "#2c3f52",
                      activeforeground="#06231f" if primary else FG,
                      disabledforeground=MUTED, relief="flat", bd=0,
                      padx=7, pady=7, cursor="hand2")
        b.grid(row=0, column=i, padx=(0, 5))
        btns[key] = b
    btns["stop"].configure(fg=BAD, activeforeground=BAD)   # 停止用警示红
    # —— 三张资源卡片 ——
    cards = tk.Frame(root, bg=BG)
    cards.grid(row=2, column=0, sticky="ew", padx=18, pady=6)
    vals = {}
    for i, (key, name) in enumerate((("ram", "可用内存 · MiB"),
                                     ("gpu", "空闲显存 · MiB"), ("load", "GPU 负载"))):
        cards.columnconfigure(i, weight=1, uniform="card")
        box = tk.Frame(cards, bg=PANEL, highlightbackground=LINE,
                       highlightthickness=1, padx=16, pady=10)
        box.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
        tk.Label(box, text=name, bg=PANEL, fg=MUTED, font=(FONT, 10)).pack(anchor="w")
        v = tk.Label(box, text="--", bg=PANEL, fg=ACC, font=(FONT, 22, "bold"))
        v.pack(anchor="w", pady=(2, 0))
        vals[key] = v
    # —— 结果表格：六列，全部随窗口宽度伸缩 ——
    tbl = tk.Frame(root, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
    tbl.grid(row=3, column=0, sticky="nsew", padx=18, pady=6)
    tbl.rowconfigure(0, weight=1)
    tbl.columnconfigure(0, weight=1)
    cols = ("配置", "轮数", "生成tok/s", "等待秒", "质量", "来源")
    tree = ttk.Treeview(tbl, columns=cols, height=6, show="headings", selectmode="browse")
    for c, w, anc in zip(cols, (280, 70, 110, 90, 90, 130),
                         ("w", "center", "e", "e", "center", "center")):
        tree.heading(c, text=c)
        tree.column(c, width=w, minwidth=60, anchor=anc)
    tree.grid(row=0, column=0, sticky="nsew")
    sb = ttk.Scrollbar(tbl, orient="vertical", command=tree.yview,
                       style="Dark.Vertical.TScrollbar")
    sb.grid(row=0, column=1, sticky="ns")
    tree.configure(yscrollcommand=sb.set)
    tree.tag_configure("odd", background="#0f1720")        # 斑马纹隔行底色
    tree.tag_configure("even", background=PANEL)
    # —— 可滚动诊断文字（只读） ——
    nb = tk.Frame(root, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
    nb.grid(row=4, column=0, sticky="nsew", padx=18, pady=(6, 14))
    nb.rowconfigure(1, weight=1)
    nb.columnconfigure(0, weight=1)
    tk.Label(nb, text="运行诊断", bg=PANEL, fg=ACC, font=(FONT, 10, "bold"),
             anchor="w", padx=12, pady=6).grid(row=0, column=0, sticky="ew")
    notes = tk.Text(nb, bg=PANEL, fg=FG, font=(FONT, 10), relief="flat", wrap="word",
                    padx=12, pady=8, height=6, spacing3=3, state="disabled",
                    insertbackground=ACC)
    notes.grid(row=1, column=0, sticky="nsew")
    nsb = ttk.Scrollbar(nb, orient="vertical", command=notes.yview,
                        style="Dark.Vertical.TScrollbar")
    nsb.grid(row=1, column=1, sticky="ns")
    notes.configure(yscrollcommand=nsb.set)

    def render(data):
        """按状态字典刷新：status/busy/ready/ram/gpu/load/rows/notes。"""
        busy, ready = bool(data.get("busy")), bool(data.get("ready"))
        status_var.set(str(data.get("status", "")))
        dot.itemconfigure(dot_id, fill=WARN if busy else ACC if ready else BAD)
        for key, low in (("ram", 16000), ("gpu", 5800)):    # 资源偏低转告警色
            n = int(data.get(key, 0))
            vals[key].configure(text=f"{n:,}", fg=WARN if n < low else ACC)
        load = int(data.get("load", 0))
        vals["load"].configure(text=f"{load}%",
                               fg=BAD if load >= 90 else WARN if load >= 70 else ACC)
        for key in ("quick", "compare", "search", "tune", "coop"):                   # busy 或未就绪禁用实验
            ok = ready and not busy
            btns[key].configure(state="normal" if ok else "disabled",
                                bg=ACC if ok else LINE, fg="#06231f" if ok else MUTED)
        btns["stop"].configure(state="normal" if busy else "disabled")  # 非 busy 禁用停止
        tree.delete(*tree.get_children())
        for i, row in enumerate(data.get("rows") or []):
            tree.insert("", "end", values=tuple(row), tags=("odd" if i % 2 else "even",))
        notes.configure(state="normal")
        notes.delete("1.0", "end")
        notes.insert("1.0", str(data.get("notes", "")))
        notes.configure(state="disabled")

    for k in ("quick", "compare", "search", "tune", "coop"):                         # 初始未就绪，实验先禁用
        btns[k].configure(state="disabled", bg=LINE, fg=MUTED)
    btns["stop"].configure(state="disabled")
    return render