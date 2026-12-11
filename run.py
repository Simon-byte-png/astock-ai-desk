#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仓库根目录启动入口：把工作目录切到 astock-desk，并复用 server.py。"""
from __future__ import annotations

import argparse
import os
import sys
import threading
import webbrowser


ROOT = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(ROOT, "astock-desk")


def _key_status(name: str) -> str:
    return "已检测到" if os.environ.get(name, "").strip() else "未配置"


def _print_banner(host: str, port: int) -> None:
    url = f"http://{host}:{port}"
    lines = [
        "",
        "=" * 56,
        "  躬行 Praxis · astock-ai-desk",
        f"  监听地址 : {url}",
        f"  DEEPSEEK_API_KEY : {_key_status('DEEPSEEK_API_KEY')}",
        f"  STEP_API_KEY     : {_key_status('STEP_API_KEY')}",
        "  提示：无 Key 也可使用模拟盘 / 回测 / 课堂快照。",
        "  配置模板见仓库根目录 .env.example",
        "=" * 56,
        "",
    ]
    print("\n".join(lines), flush=True)


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="run.py",
        description="从仓库根目录启动躬行 Praxis（stdlib HTTP 服务）。",
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("HOST", "127.0.0.1"),
        help="监听地址（默认 127.0.0.1；也可用环境变量 HOST）",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(
            os.environ.get("PORT")
            or os.environ.get("ZAOCODE_PREVIEW_PORT")
            or 8000
        ),
        help="监听端口（默认 8000；也可用环境变量 PORT）",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="启动后尝试自动打开浏览器",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(argv)

    if not os.path.isdir(APP_DIR):
        print(f"找不到应用目录：{APP_DIR}", file=sys.stderr)
        return 1
    if not os.path.isfile(os.path.join(APP_DIR, "server.py")):
        print(f"找不到启动文件：{os.path.join(APP_DIR, 'server.py')}", file=sys.stderr)
        return 1

    os.chdir(APP_DIR)
    if APP_DIR not in sys.path:
        sys.path.insert(0, APP_DIR)

    # 在导入 server 前写入环境变量，兼容其模块级 HOST/PORT 读取。
    os.environ["HOST"] = args.host
    os.environ["PORT"] = str(args.port)

    import server  # noqa: WPS433 — 故意延后导入，以便先切目录/设环境变量

    server.HOST = args.host
    server.PORT = args.port

    _print_banner(args.host, args.port)

    if args.open:
        url = f"http://{args.host}:{args.port}"

        def _open():
            try:
                webbrowser.open(url)
            except Exception:
                pass

        threading.Timer(0.6, _open).start()

    try:
        server.main()
    except SystemExit as exc:
        code = exc.code
        return int(code) if isinstance(code, int) else (0 if code is None else 1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
