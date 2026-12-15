# Lab 2 · TRAE IDE 集成 llama.cpp 的 LLM Chat 网页系统

AIoT 智能体系统设计课程 实验二 · 陶存心 24S039071 · 设计学（工业设计）

本地大模型聊天系统：llama.cpp 加载 Qwen3.5-0.8B → Express 代理 → 浏览器 SSE 流式对话。

## 架构

```
浏览器 (frontend/, 静态页面)
    │  POST /api/chat（完整对话历史 + temperature / max_tokens）
    ▼
Express 代理 (backend/server.js, :3001)
    │  POST /v1/chat/completions, stream=true（OpenAI 兼容）
    ▼
llama-server (:8080) —— Qwen3.5-0.8B-Q4_K_M.gguf
```

代理层负责三件事：收敛跨域（前端只认 3001）、把上游错误归一化为 502 + 中文文案、纯透传 SSE 分块。

## 目录

```
frontend/   index.html（界面）chat.js（SSE 解析/多轮上下文）styles.css（气泡与流式光标）
backend/    server.js（代理 + /api/health 探活）package.json
tests/      run_tests.py（Playwright 自动化测试与截图）
tools/      build_report2.py（报告生成脚本）
ext-lora/   延伸实验：LoRA 微调脚本、清洗后的数据集、训练与对比结果（见文末）
```

## 运行

**1. 准备模型**（不随仓库分发，需自行下载）

```bash
mkdir -p models
curl -L -o models/Qwen3.5-0.8B-Q4_K_M.gguf \
  https://modelscope.cn/models/unsloth/Qwen3.5-0.8B-GGUF/resolve/master/Qwen3.5-0.8B-Q4_K_M.gguf
```

**2. 安装 llama.cpp**：从 https://github.com/ggml-org/llama.cpp/releases 下载 `llama-b*-bin-win-cpu-x64.zip`，解压后把 `llama-server.exe` 所在目录加入 PATH。

**3. 启动推理服务**（保持运行）

```bash
llama-server -m models/Qwen3.5-0.8B-Q4_K_M.gguf \
  --host 127.0.0.1 --port 8080 -c 4096 --jinja --reasoning off
```

看到 `listening on http://127.0.0.1:8080` 即成功。

**4. 启动代理**

```bash
cd backend
npm install
node server.js          # 代理服务运行在 http://localhost:3001
```

**5. 打开前端**：用任意静态服务器托管 `frontend/`，例如 `python -m http.server 5500`，访问 `http://127.0.0.1:5500/index.html`。

## 实测结果

| 项目 | 结果 |
|---|---|
| 模型 | Qwen3.5-0.8B-Q4_K_M，0.75B 参数，507.8 MB，加载约 1.5 s |
| 生成速度 | 39.98 tokens/s（8 核 CPU，无 GPU） |
| 首 token 延迟 | 25 ms（短提示）／3.58 s（1216 tokens 长上下文） |
| 内存占用 | llama-server 914 MB，代理 62 MB |
| 功能测试 | 基础聊天、多轮上下文、temperature 0.1/0.9 对比、断连错误处理，四项全部通过 |

## 自动化测试

```bash
python tests/run_tests.py main     # 测试 1~3，截图写入 ../文档2/screenshots
python tests/run_tests.py error    # 测试 4（需先停止 llama-server）
```

## 延伸实验：LoRA 微调（ext-lora/）

在实验二的基础上，用公开中文指令数据对 Qwen3.5-0.8B 做 LoRA 微调，适配器转 GGUF 后由同一份 llama-server 以 `--lora` 挂载，并对同一组 8 个问题做前后对比。

```
ext-lora/scripts/  build_dataset.py（清洗+抽样）train_lora_peft.py（训练）
                   compare_bench.py（8 题测试）merge_compare.py（汇总）plot_loss.py（曲线）
ext-lora/data/     alpaca_zh_500.jsonl（500 条训练数据）dataset_stats.json（清洗统计）
ext-lora/output/   train_log.txt / step_log.jsonl / train_meta.json（训练记录）
                   public-lora.gguf（12.2 MB 适配器）compare_*.json / compare_table.md（对比结果）
```

**复现步骤**

```bash
# 1. 训练（需 torch 2.6.0+cu118 / transformers 5.2.0 / peft；GPU 6 GB 可跑）
python ext-lora/scripts/build_dataset.py        # 清洗 alpaca-gpt4-data-zh 并抽样 500 条
python ext-lora/scripts/train_lora_peft.py      # 输出 output/lora-adapter，约 45 min（RTX 2060）

# 2. 转 GGUF 并挂载
python llama.cpp-src/convert_lora_to_gguf.py output/lora-adapter \
  --base base-hf --outfile output/public-lora.gguf --outtype f16
llama-server -m models/Qwen3.5-0.8B-Q4_K_M.gguf \
  --lora output/public-lora.gguf --host 127.0.0.1 --port 8081 -c 2048 --jinja --reasoning off

# 3. 对比（基线与微调各跑一次）
python ext-lora/scripts/compare_bench.py --port 8080 --tag base
python ext-lora/scripts/compare_bench.py --port 8081 --tag lora
python ext-lora/scripts/merge_compare.py
```

**实测结果**

| 项目 | 结果 |
|---|---|
| 数据 | 48818 条原始样本 → 清洗 46050 条 → 抽样 500 条（seed=42，平均 167 token） |
| LoRA 配置 | r=16 / alpha=32 / dropout=0.05 / lr=2e-4 / 2 epoch / max_len=512 |
| 可训练参数 | 6,389,760 / 859,375,680 = **0.7435%**（适配器 24.4 MB → GGUF 12.2 MB） |
| 训练 | 125 步、45.3 min、显存峰值 4.85 GB；loss 由 1.94 收敛至约 1.0（有明显波动） |
| 对比（8 题） | 平均字数 127.8 → 109.5；首字延迟 127.8 → 136.1 ms；速度 39.9 → 37.4 tok/s |
| 效果 | 人设/风格改变明显（不再报品牌名），常识事实略有改善；限字数等硬约束与代码正确性小幅退化 |

**踩坑记录**：①fp16 直接训练在第 2 步即 NaN（RTX 2060 不支持 bf16），改用 fp32 加载基座；②Q8_0 基座缺失，按文档回退 Q4_K_M，低秩增量被 4 bit 量化误差部分抵消；③system 提示词与 `<think>` 空块必须与训练时逐字一致，否则回答为空。

## 说明

- `models/`、`node_modules/` 已加入 `.gitignore`，仓库不含模型权重。
- 前端默认请求 `http://localhost:3001/api/chat`，与 `backend/server.js` 的 PORT 保持一致；改端口需同步修改 `frontend/chat.js` 的 `API_URL`。
- 8080 只监听 127.0.0.1。若需局域网访问，须把 `--host` 改为 `0.0.0.0` 并放行防火墙入站规则，同时把前端 `API_URL` 改成局域网 IP。
