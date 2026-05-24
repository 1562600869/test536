#!/usr/bin/env python3
import argparse
import json
import os
import sys
import subprocess
import datetime
import tempfile
import shlex


DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reviews.json")


def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_week_key(date=None):
    if date is None:
        date = datetime.date.today()
    year, week, _ = date.isocalendar()
    return f"W{year}-{week:02d}"


def get_template(week_key):
    return f"""# {week_key} 周复盘

## 本周亮点

- 

## 本周遗憾

- 

## 下周计划

- 
"""


def cmd_new(args):
    data = load_data()
    week_key = get_week_key()

    if week_key in data and not args.force:
        print(f"{week_key} 已存在，使用 --force 覆盖编辑")
        sys.exit(1)

    content = data.get(week_key, get_template(week_key))

    editor_env = os.environ.get("EDITOR")
    if not editor_env:
        print("ERROR: 未设置 EDITOR 环境变量")
        sys.exit(1)

    editor_parts = shlex.split(editor_env)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".md", delete=False, encoding="utf-8"
    ) as tf:
        tf.write(content)
        tmp_path = tf.name

    try:
        subprocess.run(editor_parts + [tmp_path], check=True)
        with open(tmp_path, "r", encoding="utf-8") as f:
            new_content = f.read()
        data[week_key] = new_content
        save_data(data)
        print(f"{week_key} 已保存")
    finally:
        os.unlink(tmp_path)


def cmd_list(args):
    data = load_data()
    if not data:
        print("暂无复盘记录")
        return
    for key in sorted(data.keys(), reverse=True):
        print(key)


def cmd_show(args):
    data = load_data()
    week_key = args.week
    if week_key not in data:
        print(f"未找到 {week_key}")
        sys.exit(1)
    print(data[week_key])


SECTIONS = [
    ("## 本周亮点", "本周亮点"),
    ("## 本周遗憾", "本周遗憾"),
    ("## 下周计划", "下周计划"),
]


def parse_sections(content):
    result = {}
    current_title = None
    current_lines = []
    lines = content.splitlines()
    for line in lines:
        matched = None
        for marker, title in SECTIONS:
            if line.strip() == marker:
                matched = title
                break
        if matched is not None:
            if current_title is not None:
                result[current_title] = "\n".join(current_lines).strip()
            current_title = matched
            current_lines = []
        elif current_title is not None:
            current_lines.append(line)
    if current_title is not None:
        result[current_title] = "\n".join(current_lines).strip()
    return result


def cmd_search(args):
    data = load_data()
    keyword = args.keyword
    kw_lower = keyword.lower()
    found = []
    for key in sorted(data.keys(), reverse=True):
        content = data[key]
        sections = parse_sections(content)
        matched_sections = []
        for title, body in sections.items():
            if kw_lower in body.lower():
                matched_sections.append((title, body))
        if matched_sections:
            found.append((key, matched_sections))
    if not found:
        print(f"未找到包含 '{keyword}' 的复盘")
        return
    for key, matched_sections in found:
        print(f"=== {key} ===")
        for title, body in matched_sections:
            print(f"【{title}】")
            print(body)
            print()
        print()


def main():
    parser = argparse.ArgumentParser(description="每周复盘笔记管理工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_new = subparsers.add_parser("new", help="创建本周复盘模板")
    p_new.add_argument("--force", action="store_true", help="强制覆盖已有复盘")
    p_new.set_defaults(func=cmd_new)

    p_list = subparsers.add_parser("list", help="列出所有历史复盘")
    p_list.set_defaults(func=cmd_list)

    p_show = subparsers.add_parser("show", help="查看某周复盘")
    p_show.add_argument("week", help="周标识，如 W2024-03")
    p_show.set_defaults(func=cmd_show)

    p_search = subparsers.add_parser("search", help="全文搜索复盘内容")
    p_search.add_argument("keyword", help="搜索关键词")
    p_search.set_defaults(func=cmd_search)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
