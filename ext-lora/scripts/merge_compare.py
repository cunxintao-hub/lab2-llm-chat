# -*- coding: utf-8 -*-
"""合并基数模型与 LoRA 模型的 8 题结果，输出指标表与逐题对照文本。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'output'

base = json.loads((OUT / 'compare_base.json').read_text(encoding='utf-8'))
lora = json.loads((OUT / 'compare_lora.json').read_text(encoding='utf-8'))
bmap = {r['id']: r for r in base['results']}
lmap = {r['id']: r for r in lora['results']}

LIST_RE = re.compile(r'(^|\n)\s*(\d+[\.、)]|[-*]\s|\u2460)')
CODE_RE = re.compile(r'```|def \w+\(|return ')


def fmt_metrics(t):
    """粗略的结构化指标：是否分点、是否含代码、平均句长。"""
    if not t:
        return {}
    sents = [s for s in re.split(r'[。！？!?\n]', t) if s.strip()]
    return {
        'list': bool(LIST_RE.search(t)),
        'code': bool(CODE_RE.search(t)),
        'avg_sent': round(sum(len(s) for s in sents) / max(1, len(sents)), 1),
        'paras': len([p for p in t.split('\n') if p.strip()]),
    }


rows = []
for qid in ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7', 'Q8']:
    b, l = bmap[qid], lmap[qid]
    mb, ml = fmt_metrics(b['text']), fmt_metrics(l['text'])
    rows.append({
        'id': qid, 'question': b['question'],
        'base_chars': b['chars'], 'lora_chars': l['chars'],
        'base_tok': b['completion_tokens'], 'lora_tok': l['completion_tokens'],
        'base_first_ms': b['first_token_ms'], 'lora_first_ms': l['first_token_ms'],
        'base_tps': b['tok_per_s'], 'lora_tps': l['tok_per_s'],
        'base_list': mb.get('list'), 'lora_list': ml.get('list'),
        'base_avg_sent': mb.get('avg_sent'), 'lora_avg_sent': ml.get('avg_sent'),
    })


def avg(key, tag):
    vals = [r[key] for r in rows]
    return round(sum(vals) / len(vals), 1)


summary = {
    'base': {'chars': avg('base_chars', 'b'), 'tokens': avg('base_tok', 'b'),
             'first_ms': avg('base_first_ms', 'b'), 'tps': avg('base_tps', 'b'),
             'list_rate': round(sum(1 for r in rows if r['base_list']) / len(rows), 2),
             'avg_sent': avg('base_avg_sent', 'b')},
    'lora': {'chars': avg('lora_chars', 'b'), 'tokens': avg('lora_tok', 'b'),
             'first_ms': avg('lora_first_ms', 'b'), 'tps': avg('lora_tps', 'b'),
             'list_rate': round(sum(1 for r in rows if r['lora_list']) / len(rows), 2),
             'avg_sent': avg('lora_avg_sent', 'b')},
}

md = ['# 微调前后 8 题对比', '',
      '| 题号 | 问题 | 基数模型字数 | LoRA 字数 | 基数 tok | LoRA tok | 基数首字(ms) | LoRA 首字(ms) | 基数 tok/s | LoRA tok/s |',
      '|---|---|---|---|---|---|---|---|---|---|']
for r in rows:
    md.append(f"| {r['id']} | {r['question'][:16]} | {r['base_chars']} | {r['lora_chars']} | "
              f"{r['base_tok']} | {r['lora_tok']} | {r['base_first_ms']} | {r['lora_first_ms']} | "
              f"{r['base_tps']} | {r['lora_tps']} |")
md += ['', '## 汇总', '', '| 指标 | 基数模型 | LoRA 微调后 |', '|---|---|---|',
       f"| 平均回答字数 | {summary['base']['chars']} | {summary['lora']['chars']} |",
       f"| 平均 token | {summary['base']['tokens']} | {summary['lora']['tokens']} |",
       f"| 平均首字延迟(ms) | {summary['base']['first_ms']} | {summary['lora']['first_ms']} |",
       f"| 平均生成速度(tok/s) | {summary['base']['tps']} | {summary['lora']['tps']} |",
       f"| 列表化回答比例 | {summary['base']['list_rate']} | {summary['lora']['list_rate']} |",
       f"| 平均句长(字) | {summary['base']['avg_sent']} | {summary['lora']['avg_sent']} |", '']

md += ['## 逐题回答对照', '']
for qid in ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7', 'Q8']:
    b, l = bmap[qid], lmap[qid]
    md += [f'### {qid}　{b["question"]}', '', f'**基数模型（{b["chars"]} 字）**', '', b['text'], '',
           f'**LoRA 微调后（{l["chars"]} 字）**', '', l['text'], '', '---', '']

(OUT / 'compare_table.md').write_text('\n'.join(md), encoding='utf-8')
(OUT / 'compare_summary.json').write_text(json.dumps({'rows': rows, 'summary': summary},
                                                     ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2))
print('[ok] output/compare_table.md')
