# -*- coding: utf-8 -*-
"""从 ModelScope 的 AI-ModelScope/alpaca-gpt4-data-zh 清洗并抽样，生成 LoRA 微调数据集。

输入：data/alpaca-gpt4-data-zh-train.csv（原始公开数据，31.8 MB，3 列 instruction/input/output）
输出：data/alpaca_zh_500.jsonl（500 条，seed=42）、data/dataset_stats.json（清洗统计）
"""
import csv
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'data' / 'alpaca-gpt4-data-zh-train.csv'
OUT = ROOT / 'data' / 'alpaca_zh_500.jsonl'
STATS = ROOT / 'data' / 'dataset_stats.json'

# 与推理侧保持完全一致的 system 提示词（微调与部署必须一致，否则分布偏移）
SYSTEM = '你是一个乐于助人的中文AI助手，回答要简洁准确。'
SEED = 42
N_SAMPLE = 500
MIN_OUT, MAX_OUT = 10, 1200      # output 过短无学习价值，过长（>1200 字）超出 512 token 截断范围
MIN_IN = 2

CTRL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')


def normalize(text):
    """统一换行、去掉控制字符、去首尾空白。"""
    if not text:
        return ''
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = CTRL.sub('', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def main():
    with SRC.open('r', encoding='utf-8', newline='') as f:
        raw = list(csv.DictReader(f))

    stat = {'raw_rows': len(raw)}
    seen = set()
    cleaned = []
    drop = {'empty': 0, 'too_short': 0, 'too_long': 0, 'dup': 0, 'no_chinese': 0}
    han = re.compile(r'[\u4e00-\u9fa5]')

    for row in raw:
        ins = normalize(row.get('instruction'))
        inp = normalize(row.get('input'))
        out = normalize(row.get('output'))
        if not ins or not out:
            drop['empty'] += 1
            continue
        if len(ins) < MIN_IN or len(out) < MIN_OUT:
            drop['too_short'] += 1
            continue
        if len(out) > MAX_OUT:
            drop['too_long'] += 1
            continue
        if not han.search(ins) or not han.search(out):
            drop['no_chinese'] += 1
            continue
        key = (ins, inp)
        if key in seen:
            drop['dup'] += 1
            continue
        seen.add(key)
        cleaned.append({'instruction': ins, 'input': inp, 'output': out})

    stat['after_clean'] = len(cleaned)
    stat['dropped'] = drop
    stat['clean_ratio'] = round(len(cleaned) / len(raw), 4)

    random.seed(SEED)
    sample = random.sample(cleaned, N_SAMPLE)
    # 按 output 长度升序写入，训练早期短样本先出现、loss 更平滑
    sample.sort(key=lambda x: len(x['output']))

    with OUT.open('w', encoding='utf-8') as f:
        for item in sample:
            rec = {'system': SYSTEM, **item}
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')

    lens = [len(x['output']) for x in sample]
    inst_lens = [len(x['instruction']) + len(x['input']) for x in sample]
    stat.update({
        'seed': SEED,
        'sample_size': len(sample),
        'system_prompt': SYSTEM,
        'output_chars': {
            'min': min(lens), 'max': max(lens),
            'mean': round(sum(lens) / len(lens), 1),
            'median': sorted(lens)[len(lens) // 2],
        },
        'instruction_chars': {
            'min': min(inst_lens), 'max': max(inst_lens),
            'mean': round(sum(inst_lens) / len(inst_lens), 1),
        },
        'with_input_field': sum(1 for x in sample if x['input']),
        'est_tokens_output': round(sum(lens) / 1.55),   # 中文约 1.55 字/token 的经验估算
        'est_total_tokens_2epoch': round((sum(lens) / 1.55 + sum(inst_lens) / 1.55) * 2),
    })
    STATS.write_text(json.dumps(stat, ensure_ascii=False, indent=2), encoding='utf-8')

    print(json.dumps(stat, ensure_ascii=False, indent=2))
    print('\n前 2 条样例：')
    for item in sample[:2]:
        print(json.dumps({'system': SYSTEM, **item}, ensure_ascii=False)[:400])


if __name__ == '__main__':
    main()
