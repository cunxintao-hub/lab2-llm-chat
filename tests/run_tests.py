# -*- coding: utf-8 -*-
"""Lab2 系统测试：真实浏览器驱动四项测试，采集指标并截图。

用法：
  python tests/run_tests.py main     # 测试1~3：基础聊天 / 多轮 / 参数对比
  python tests/run_tests.py error    # 测试4：关闭 llama-server 后的错误提示
"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:5500/frontend/index.html"
SHOT = Path("d:/桌面/陶存心作业/文档2/screenshots")
SHOT.mkdir(parents=True, exist_ok=True)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def bubbles(page):
    return page.query_selector_all(".message .bubble")


def wait_stream_done(page, prev_count: int, timeout_s: float = 150) -> dict:
    """以前端移除 .streaming 类为结束信号，返回首 token 延迟与总耗时。"""
    t0 = time.time()
    first_token_at = None
    last_text = ""

    while time.time() - t0 < timeout_s:
        bs = bubbles(page)
        if len(bs) > prev_count:
            text = bs[-1].inner_text()
            if text and first_token_at is None:
                first_token_at = time.time() - t0
            last_text = text or last_text
        # 结束信号：已经没有正在流式的消息，且拿到了内容
        if page.query_selector(".message.streaming") is None and last_text:
            break
        if page.query_selector(".message.error") is not None:
            break
        time.sleep(0.15)

    return {
        "answer": last_text,
        "chars": len(last_text),
        "first_token_ms": round(first_token_at * 1000) if first_token_at else None,
        "total_ms": round((time.time() - t0) * 1000),
        "still_streaming": bool(page.query_selector(".message.streaming")),
    }


def send(page, text: str) -> None:
    page.fill("#user-input", text)
    page.click("#send-btn")


def main(stage: str) -> None:
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True,
                              args=["--disable-blink-features=AutomationControlled"])
        page = b.new_page(user_agent=UA, viewport={"width": 1280, "height": 800})
        page.goto(URL, timeout=30000)
        page.wait_for_timeout(2500)

        if stage == "main":
            # 测试1：基础聊天 + 流式输出（中途截一张证明是逐字出现）
            n0 = len(bubbles(page))
            send(page, "介绍一下量子计算")
            page.wait_for_timeout(700)
            page.screenshot(path=str(SHOT / "01_streaming_midway.png"))
            r1 = wait_stream_done(page, n0)
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOT / "02_basic_chat.png"))
            results.append({"test": "测试1 基础聊天(流式)", **r1})

            # 测试2：多轮上下文（追问代词“它”）
            n1 = len(bubbles(page))
            send(page, "它的应用场景有哪些？请分点说明")
            r2 = wait_stream_done(page, n1)
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOT / "03_multi_turn.png"))
            keeps_ctx = any(k in r2["answer"] for k in ("量子", "计算", "场景"))
            results.append({"test": "测试2 多轮上下文", "keeps_context": keeps_ctx, **r2})

            # 测试3：参数调整（temperature 0.1 vs 0.9，同一问题）
            page.evaluate("""() => {
                const s = document.getElementById('temperature');
                s.value = '0.1';
                s.dispatchEvent(new Event('input', {bubbles: true}));
            }""")
            page.click("#clear-btn")
            page.wait_for_timeout(400)
            n2 = len(bubbles(page))
            send(page, "列出3个Python基础语法")
            r3 = wait_stream_done(page, n2)
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOT / "04_temp_0.1.png"))
            results.append({"test": "测试3a temperature=0.1", "temperature": 0.1, **r3})

            page.evaluate("""() => {
                const s = document.getElementById('temperature');
                s.value = '0.9';
                s.dispatchEvent(new Event('input', {bubbles: true}));
            }""")
            page.click("#clear-btn")
            page.wait_for_timeout(400)
            n3 = len(bubbles(page))
            send(page, "列出3个Python基础语法")
            r4 = wait_stream_done(page, n3)
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOT / "05_temp_0.9.png"))
            results.append({"test": "测试3b temperature=0.9", "temperature": 0.9, **r4})

            # 浅色主题截图（证明主题切换可用）
            page.click("#theme-toggle")
            page.wait_for_timeout(600)
            page.screenshot(path=str(SHOT / "06_light_theme.png"))

        elif stage == "error":
            # 测试4：llama-server 已关闭的情况下发送消息
            n0 = len(bubbles(page))
            send(page, "你好，测试一下断连提示")
            page.wait_for_timeout(4000)
            bs = bubbles(page)
            err_text = bs[-1].inner_text() if len(bs) > n0 else ""
            status = page.query_selector("#status-text").inner_text()
            page.screenshot(path=str(SHOT / "07_error_state.png"))
            results.append({"test": "测试4 错误处理", "bubble": err_text, "status": status,
                            "shows_error": ("错" in err_text) or ("连接" in err_text)})

        b.close()

    out = Path("d:/桌面/陶存心作业/文档2/test_results.json")
    prev = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
    prev.extend(results)
    out.write_text(json.dumps(prev, ensure_ascii=False, indent=2), encoding="utf-8")

    for r in results:
        print(json.dumps({k: (v[:80] if isinstance(v, str) else v) for k, v in r.items()},
                         ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "main")
