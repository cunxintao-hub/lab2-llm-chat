# -*- coding: utf-8 -*-
"""绘制 LoRA 训练 loss 曲线（读 output/step_log.jsonl）。"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'output' / 'step_log.jsonl'
DST = Path(r'd:\桌面\陶存心作业\文档2\screenshots\09_lora_loss_curve.png')

rows = [json.loads(l) for l in SRC.read_text(encoding='utf-8').splitlines() if l.strip()]
steps = [r['step'] for r in rows]
loss = [r['loss'] for r in rows]
lr = [r['lr'] for r in rows]

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=200)
ax.plot(steps, loss, color='#2563eb', lw=1.4, marker='o', ms=2.6, label='训练 loss')
# 10 点滑动平均，展示收敛趋势
win = 5
if len(loss) >= win:
    ma = [sum(loss[max(0, i - win + 1):i + 1]) / len(loss[max(0, i - win + 1):i + 1]) for i in range(len(loss))]
    ax.plot(steps, ma, color='#f97316', lw=2.2, label=f'{win} 步滑动平均')
ax.set_xlabel('优化步数（step）', fontsize=10)
ax.set_ylabel('loss', fontsize=10)
ax.grid(alpha=0.25, ls='--')
ax.legend(fontsize=9, frameon=False)

ax2 = ax.twinx()
ax2.plot(steps, lr, color='#94a3b8', lw=1.0, ls=':', label='学习率')
ax2.set_ylabel('learning rate', fontsize=9, color='#94a3b8')
ax2.tick_params(axis='y', colors='#94a3b8')
ax2.spines['right'].set_color('#cbd5e1')

plt.tight_layout()
DST.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(DST)
print('[ok]', DST, f'{len(rows)} 个日志点')
