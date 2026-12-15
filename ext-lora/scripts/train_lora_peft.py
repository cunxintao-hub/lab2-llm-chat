# -*- coding: utf-8 -*-
"""Qwen3.5-0.8B LoRA 微调（PEFT）。

- 数据：data/alpaca_zh_500.jsonl（公开数据 alpaca-gpt4-data-zh 清洗抽样 500 条）
- 配置：r=16, alpha=32, dropout=0.05, lr=2e-4, epochs=2, completion_only_loss=True
- 输出：output/lora-adapter/（adapter_config.json + adapter_model.safetensors）
         output/train_log.txt、output/train_meta.json、output/step_log.jsonl
"""
import json
import math
import os
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'base-hf'
DATA = ROOT / 'data' / 'alpaca_zh_500.jsonl'
OUT = ROOT / 'output'
ADAPTER = OUT / 'lora-adapter'

CFG = dict(
    r=16, lora_alpha=32, lora_dropout=0.05, lr=2e-4,
    epochs=2, max_len=512, batch=1, grad_accum=8,
    warmup=10, seed=42, weight_decay=0.0,
)
TARGETS = ['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj']

# RTX 2060（sm_75）不支持 bf16，fp16 直接训练在该模型上第 2 步即出现 NaN 梯度，
# 故主体权重用 fp32（LoRA 参数量仅 0.74%，显存可承受）。
DTYPE = torch.float32

OUT.mkdir(parents=True, exist_ok=True)
LOG_TXT = OUT / 'train_log.txt'
LOG_JSONL = OUT / 'step_log.jsonl'
for p in (LOG_TXT, LOG_JSONL):
    if p.exists():
        p.unlink()


def log(msg, also_print=True):
    if also_print:
        print(msg, flush=True)
    with LOG_TXT.open('a', encoding='utf-8') as f:
        f.write(msg + '\n')


def load_model():
    """兼容 transformers 5.x（dtype 参数）与 4.x（torch_dtype 参数）。"""
    import transformers
    from transformers import AutoConfig, AutoModelForCausalLM

    kwargs = {}
    try:
        AutoConfig.from_pretrained(BASE)  # 触发一次配置解析，失败会在此暴露
    except Exception as e:
        raise SystemExit(f'配置加载失败: {e}')

    candidates = []
    if hasattr(transformers, 'Qwen3_5ForConditionalGeneration'):
        candidates.append(transformers.Qwen3_5ForConditionalGeneration)
    candidates.append(AutoModelForCausalLM)

    last = None
    for cls in candidates:
        for key in ('dtype', 'torch_dtype'):
            try:
                return cls.from_pretrained(BASE, **{key: DTYPE}), cls.__name__, key
            except TypeError as e:
                last = e
            except Exception as e:
                last = e
                break
    raise SystemExit(f'模型加载失败: {last}')


def build_samples(tok):
    """把 jsonl 转成 input_ids / labels，labels 只在 assistant 回答部分有值（completion_only_loss）。"""
    samples, skipped = [], 0
    for line in DATA.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        user = rec['instruction'] + (('\n' + rec['input']) if rec.get('input') else '')
        prefix_msgs = [{'role': 'system', 'content': rec['system']},
                       {'role': 'user', 'content': user}]
        prompt_text = tok.apply_chat_template(prefix_msgs, tokenize=False, add_generation_prompt=True)
        full_text = tok.apply_chat_template(prefix_msgs + [{'role': 'assistant', 'content': rec['output']}],
                                            tokenize=False, add_generation_prompt=False)
        if not full_text.startswith(prompt_text):
            skipped += 1
            continue
        prompt_ids = tok(prompt_text, add_special_tokens=False)['input_ids']
        full_ids = tok(full_text, add_special_tokens=False)['input_ids']
        if len(full_ids) > CFG['max_len']:
            full_ids = full_ids[:CFG['max_len']]
        labels = [-100] * min(len(prompt_ids), len(full_ids)) + full_ids[len(prompt_ids):]
        if all(l == -100 for l in labels):
            skipped += 1
            continue
        samples.append({'input_ids': full_ids, 'labels': labels})
    return samples, skipped


def collate(batch, pad_id):
    m = max(len(x['input_ids']) for x in batch)
    ids, labs, mask = [], [], []
    for x in batch:
        n = m - len(x['input_ids'])
        ids.append(x['input_ids'] + [pad_id] * n)
        labs.append(x['labels'] + [-100] * n)
        mask.append([1] * len(x['input_ids']) + [0] * n)
    return (torch.tensor(ids), torch.tensor(mask), torch.tensor(labs))


def main():
    random.seed(CFG['seed'])
    torch.manual_seed(CFG['seed'])
    use_cuda = torch.cuda.is_available()
    device = 'cuda' if use_cuda else 'cpu'

    log('=' * 78)
    log('Qwen3.5-0.8B LoRA 微调 —— 环境与配置')
    log('=' * 78)
    log(f'torch {torch.__version__} | cuda available={use_cuda} | device={device}')
    if use_cuda:
        log(f'GPU: {torch.cuda.get_device_name(0)} | 显存 {torch.cuda.get_device_properties(0).total_memory/1024**3:.2f} GB '
            f'| capability sm_{"".join(map(str, torch.cuda.get_device_capability(0)))}')
    log(f'配置: r={CFG["r"]} alpha={CFG["lora_alpha"]} dropout={CFG["lora_dropout"]} lr={CFG["lr"]} '
        f'epochs={CFG["epochs"]} max_len={CFG["max_len"]} batch={CFG["batch"]}x{CFG["grad_accum"]}')

    tok = AutoTokenizer.from_pretrained(BASE)
    samples, skipped = build_samples(tok)
    avg_len = sum(len(s['input_ids']) for s in samples) / len(samples)
    sup_tokens = sum(sum(1 for l in s['labels'] if l != -100) for s in samples)
    log(f'训练样本 {len(samples)} 条（模板前缀不匹配跳过 {skipped} 条），平均长度 {avg_len:.0f} token，'
        f'监督 token 共 {sup_tokens}')

    model, cls_name, dtype_key = load_model()
    log(f'模型类 {cls_name}（参数 {dtype_key}=fp32），参数量 '
        f'{sum(p.numel() for p in model.parameters())/1e6:.1f} M')
    if use_cuda:
        model = model.to('cuda')

    cfg = LoraConfig(r=CFG['r'], lora_alpha=CFG['lora_alpha'], lora_dropout=CFG['lora_dropout'],
                     target_modules=TARGETS, bias='none', task_type='CAUSAL_LM')
    model = get_peft_model(model, cfg)
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    log(f'可训练参数 {trainable:,} / 总参数 {total:,} = {trainable/total*100:.4f}%')

    model.config.use_cache = False
    try:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant': False})
        model.enable_input_require_grads()
        log('已启用 gradient checkpointing（非重入模式）')
    except Exception as e:
        log(f'gradient checkpointing 未启用: {e}')

    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=CFG['lr'], weight_decay=CFG['weight_decay'])
    micro_per_epoch = math.ceil(len(samples) / CFG['batch'])
    total_steps = math.ceil(micro_per_epoch / CFG['grad_accum']) * CFG['epochs']

    def lr_at(step):
        if step < CFG['warmup']:
            return CFG['lr'] * (step + 1) / CFG['warmup']
        prog = (step - CFG['warmup']) / max(1, total_steps - CFG['warmup'])
        return CFG['lr'] * 0.1 + (CFG['lr'] * 0.9) * 0.5 * (1 + math.cos(math.pi * prog))

    log(f'优化步数 {total_steps}（每步 {CFG["batch"]}×{CFG["grad_accum"]}={CFG["batch"]*CFG["grad_accum"]} 条）')
    log('-' * 78)
    log('step | epoch |    loss |       lr | grad_norm |  tokens |   it/s')

    pad_id = tok.pad_token_id or tok.eos_token_id
    model.train()
    step = 0
    t0 = time.time()
    micro_id = 0
    for epoch in range(1, CFG['epochs'] + 1):
        order = list(range(len(samples)))
        random.shuffle(order)
        batches = [order[i:i + CFG['batch']] for i in range(0, len(order), CFG['batch'])]
        for bi, idxs in enumerate(batches):
            ids, mask, labs = collate([samples[j] for j in idxs], pad_id)
            ids, mask, labs = ids.to(device), mask.to(device), labs.to(device)
            micro_id += 1

            out = model(input_ids=ids, attention_mask=mask, labels=labs)
            loss = out.loss
            (loss / CFG['grad_accum']).backward()

            is_last = (epoch == CFG['epochs'] and bi == len(batches) - 1)
            if micro_id % CFG['grad_accum'] != 0 and not is_last:
                continue

            gn = torch.nn.utils.clip_grad_norm_(params, 1.0)
            lr = lr_at(step)
            for g in opt.param_groups:
                g['lr'] = lr
            opt.step()
            opt.zero_grad(set_to_none=True)
            step += 1

            if step % 5 == 0 or step <= 3 or step == total_steps:
                el = time.time() - t0
                ntok = int(mask.sum())
                line = (f'{step:4d} | {epoch:5d} | {loss.item():8.4f} | {lr:.2e} | {float(gn):9.3f} | '
                        f'{ntok:7d} | {1/ (el/max(1,step)):7.2f}')
                log(line)
                with LOG_JSONL.open('a', encoding='utf-8') as f:
                    f.write(json.dumps({'step': step, 'epoch': epoch, 'loss': round(loss.item(), 5),
                                        'lr': lr, 'grad_norm': round(float(gn), 4), 'tokens': ntok,
                                        'elapsed_s': round(el, 1)}) + '\n')

    dur = time.time() - t0
    log('-' * 78)
    log(f'训练完成：{step} 步，用时 {dur/60:.1f} min，平均 {dur/step:.2f} s/step')
    if use_cuda:
        log(f'显存峰值 {torch.cuda.max_memory_allocated()/1024**3:.2f} GB / '
            f'{torch.cuda.get_device_properties(0).total_memory/1024**3:.2f} GB')

    ADAPTER.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(ADAPTER)
    log(f'适配器已保存到 {ADAPTER}')
    size = sum(f.stat().st_size for f in ADAPTER.glob('*') if f.is_file())
    meta = {
        'base_model': 'Qwen/Qwen3.5-0.8B', 'model_class': cls_name,
        'torch': torch.__version__, 'device': device,
        'gpu': torch.cuda.get_device_name(0) if use_cuda else 'cpu',
        'trainable_params': trainable, 'total_params': total,
        'trainable_ratio': round(trainable / total * 100, 4),
        'samples': len(samples), 'avg_len': round(avg_len, 1), 'supervised_tokens': sup_tokens,
        'steps': step, 'duration_min': round(dur / 60, 2), 'adapter_mb': round(size / 1024**2, 2),
        'cfg': CFG, 'target_modules': TARGETS,
    }
    (OUT / 'train_meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    log(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
