# -*- coding: utf-8 -*-
"""微调前后 8 题对比测试：向 llama-server 发同样的 8 个问题，落盘回答与性能指标。

用法：
    python compare_bench.py --port 8080 --tag base        # 未挂载 LoRA
    python compare_bench.py --port 8081 --tag lora        # 挂载 public-lora.gguf
"""
import argparse
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'output'
OUT.mkdir(parents=True, exist_ok=True)

SYSTEM = '你是一个乐于助人的中文AI助手，回答要简洁准确。'

QUESTIONS = [
    ('Q1', '你好，请用一句话介绍你自己。'),
    ('Q2', '水的沸点是多少？高海拔地区会有什么变化？'),
    ('Q3', '用 Python 写一个快速排序（超纲题）。'),
    ('Q4', '用三句话解释什么是 LoRA 微调。'),
    ('Q5', '列出 3 个保护视力的日常习惯，用编号列表回答。'),
    ('Q6', '把这句话翻译成英文：这个周末我们一起去爬山吧。'),
    ('Q7', '为「熬夜」写一句不超过 20 字的提醒语。'),
    ('Q8', '请用一句话总结：坚持每天阅读 30 分钟，一年下来能积累大量知识。'),
]


def ask(port, q, timeout=120):
    url = f'http://127.0.0.1:{port}/v1/chat/completions'
    payload = {
        'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': q}],
        'stream': True, 'temperature': 0.3, 'top_p': 0.9, 'max_tokens': 400, 'seed': 42,
    }
    t0 = time.time()
    first = None
    text, chunks = '', 0
    usage = {}
    with requests.post(url, json=payload, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        for raw in r.iter_lines(decode_unicode=False):
            if not raw:
                continue
            line = raw.decode('utf-8', 'ignore').strip()
            if not line.startswith('data:'):
                continue
            data = line[5:].strip()
            if data == '[DONE]':
                break
            try:
                obj = json.loads(data)
            except json.JSONDecodeError:
                continue
            if 'usage' in obj and obj['usage']:
                usage = obj['usage']
            ch = (obj.get('choices') or [{}])[0].get('delta', {}).get('content')
            if ch:
                if first is None:
                    first = time.time() - t0
                text += ch
                chunks += 1
    total = time.time() - t0
    n_tok = usage.get('completion_tokens') or chunks
    return {
        'text': text.strip(), 'chars': len(text.strip()), 'chunks': chunks,
        'completion_tokens': n_tok,
        'first_token_ms': round((first or 0) * 1000), 'total_ms': round(total * 1000),
        'tok_per_s': round(n_tok / total, 2) if total else 0,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8080)
    ap.add_argument('--tag', default='base')
    args = ap.parse_args()

    r = requests.get(f'http://127.0.0.1:{args.port}/v1/models', timeout=10).json()
    model_id = r['data'][0]['id']

    results = []
    for qid, q in QUESTIONS:
        res = ask(args.port, q)
        res.update({'id': qid, 'question': q})
        results.append(res)
        print(f'[{qid}] {res["chars"]}字 {res["completion_tokens"]}tok '
              f'首字{res["first_token_ms"]}ms {res["tok_per_s"]}tok/s', flush=True)

    path = OUT / f'compare_{args.tag}.json'
    path.write_text(json.dumps({'tag': args.tag, 'port': args.port, 'model_id': model_id,
                                'system': SYSTEM, 'results': results},
                               ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'已保存 {path}')


if __name__ == '__main__':
    main()
