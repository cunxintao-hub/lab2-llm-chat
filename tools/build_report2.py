# -*- coding: utf-8 -*-
"""用真实运行数据填充《实验报告二》空白样板，输出 docx。"""
import copy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

TPL = Path(r'd:\桌面\作业\2\实验报告二 - TRAE IDE集成llama.cpp LLM Chat网页系统（空白样板）.docx')
OUT = Path(r'd:\桌面\陶存心作业\文档2\实验报告二 - TRAE IDE集成llama.cpp LLM Chat网页系统.docx')
SHOT = Path(r'd:\桌面\陶存心作业\文档2\screenshots')

doc = Document(str(TPL))


def style_run(run, size=10.5, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')


def fill_par(par, text, size=10.5, bold=False):
    for r in list(par.runs):
        r._element.getparent().remove(r._element)
    style_run(par.add_run(text), size, bold)


def set_cell(cell, text, size=9):
    par = cell.paragraphs[0]
    for r in list(par.runs):
        r._element.getparent().remove(r._element)
    style_run(par.add_run(text), size)


def fill_table(idx, rows, start=1):
    tb = doc.tables[idx]
    for i, row in enumerate(rows):
        if start + i >= len(tb.rows):
            break
        for j, val in enumerate(row):
            if j < len(tb.columns):
                set_cell(tb.rows[start + i].cells[j], val)


def new_par_after(anchor, text='', size=10.5):
    p = copy.deepcopy(anchor._p)
    for child in list(p):
        if child.tag.endswith('}r'):
            p.remove(child)
    anchor._p.addnext(p)
    par = Paragraph(p, anchor._parent)
    if text:
        style_run(par.add_run(text), size)
    par.paragraph_format.first_line_indent = Pt(21)
    return par


def insert_figure(anchor, img: Path, caption: str, width_cm=14.5):
    p = copy.deepcopy(anchor._p)
    for child in list(p):
        if child.tag.endswith('}r'):
            p.remove(child)
    anchor._p.addnext(p)
    pic = Paragraph(p, anchor._parent)
    pic.paragraph_format.first_line_indent = Pt(0)
    pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pic.add_run().add_picture(str(img), width=Cm(width_cm))

    cap = copy.deepcopy(p)
    pic._p.addnext(cap)
    cap_par = Paragraph(cap, anchor._parent)
    for child in list(cap_par._p):
        if child.tag.endswith('}r'):
            cap_par._p.remove(child)
    cap_par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_par.paragraph_format.first_line_indent = Pt(0)
    style_run(cap_par.add_run(caption), 9)
    return cap_par


def par_by_text(prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise KeyError(prefix)


def fill_block(after_prefix, texts):
    anchor = par_by_text(after_prefix)
    idx = 0
    node = anchor._p.getnext()
    while node is not None and idx < len(texts):
        par = Paragraph(node, anchor._parent)
        if par.text.strip().startswith('＿'):
            fill_par(par, texts[idx])
            idx += 1
        elif par.text.strip():
            break
        node = node.getnext()
    last = anchor
    while idx < len(texts):
        last = new_par_after(last, texts[idx])
        idx += 1


# ------------------------------------------------ 表0 基本信息
t0 = doc.tables[0]
set_cell(t0.rows[0].cells[1], 'AIoT智能体系统设计（综合课程设计）')
set_cell(t0.rows[0].cells[3], '设计学（工业设计）')
set_cell(t0.rows[2].cells[1], '陶存心')
set_cell(t0.rows[2].cells[3], '24S039071')
set_cell(t0.rows[3].cells[1], '2026-12-15')
set_cell(t0.rows[3].cells[3], '曾国坤')

# ------------------------------------------------ 一、实验目的
fill_block('一、实验目的', [
    '1. 打通「模型—服务—应用」三层链路：用 llama.cpp 在本机加载量化后的 Qwen3.5-0.8B，把大模型变成可被 HTTP 调用的本地服务，理解 llama-server 的 OpenAI 兼容接口设计。',
    '2. 理解代理层的价值：前端不直连 8080，而是经 Express（3001）转发，由代理统一处理跨域、请求校验、错误映射与日志，体会生产环境为何普遍保留这一层。',
    '3. 掌握流式对话的实现机制：服务端以 SSE 逐块推送 chat.completion.chunk，前端解析 data: 前缀行、取 choices[0].delta.content 累加渲染，[DONE] 作为结束标记，从而让 0.8B 小模型也有逐字输出的体验。',
    '4. 建立可复现的验证意识：四项功能测试逐项记录预期与实际结果，性能指标从 llama-server 日志与前端计时双侧取证，不虚构数据。',
])

# ------------------------------------------------ 表1 环境
fill_table(1, [
    ('操作系统', 'Windows 11（x64）', '承载全部服务与浏览器测试'),
    ('硬件', 'AMD Ryzen 7 4800H（8 核）/ 16 GB 内存 / RTX 2060 6 GB', '推理走 CPU 后端；延伸实验的 LoRA 训练使用该卡（CUDA 11.8）'),
    ('Node.js', 'v24.14.0，npm 11.9.0', '运行 Express 代理与依赖安装'),
    ('llama.cpp', 'b13304（llama-server 1.1.1-dev，win-cpu-x64 预编译版）', '模型加载与 HTTP 推理服务'),
    ('模型', 'Qwen3.5-0.8B-Q4_K_M.gguf（507.8 MB）', '对话生成'),
    ('辅助工具', 'Microsoft Edge + Playwright 1.66 / Python 3.12', '浏览器自动化测试、截图与数据整理'),
])

# ------------------------------------------------ 表2 部署步骤
fill_table(2, [
    ('1. 安装 llama.cpp', '从 GitHub Releases 下载 llama-b13304-bin-win-cpu-x64.zip 并解压（winget 源中无该包）',
     'llama-server --version → version: 1.1.1-dev (build 13304, commit 2dbf557c4)，built with Clang 22.1.8'),
    ('2. 下载模型', 'curl 从 ModelScope 的 unsloth/Qwen3.5-0.8B-GGUF 拉取 Q4_K_M 量化文件到 models/',
     '507.8 MB，平均 3.5 MB/s，用时 2 分 25 秒；文件头校验 magic=GGUF，分片请求返回 206'),
    ('3. 验证可执行文件', 'llama-cli --version 与 llama-server --version',
     '两者均输出 1.1.1-dev (build 13304)，工具链完整'),
    ('4. 启动推理服务', 'llama-server -m models/Qwen3.5-0.8B-Q4_K_M.gguf --host 127.0.0.1 --port 8080 -c 4096 --jinja --reasoning off',
     'load_model: loading model … / initializing, n_slots = 4, n_ctx_slot = 4096 / model loaded / listening on http://127.0.0.1:8080（启动约 1.5 s）'),
    ('5. 接口验证', 'curl http://127.0.0.1:8080/v1/models；POST /v1/chat/completions（stream=false）',
     '/v1/models 返回 meta（n_ctx 4096、n_params 752393024、ftype Q4_K - Medium）；对话返回 34 tokens / 825 ms'),
])

# ------------------------------------------------ 表3 模型加载信息
fill_table(3, [
    ('Qwen3.5-0.8B-Q4_K_M.gguf',
     '0.75B（752,393,024）',
     'Q4_K_M（4 bit，分组 scale 量化）',
     '507.8 MB',
     '1.33 s'),
    ('Qwen3.5-0.8B-Q4_K_M + public-lora.gguf（延伸实验挂载）',
     '0.75B + 6.39M LoRA 参数',
     'Q4_K_M + LoRA 适配器 F16',
     '507.8 MB + 12.2 MB',
     '1.48 s'),
    ('Qwen3.5-0.8B-HF（fp32 原始权重，LoRA 训练用）',
     '0.86B（859,375,680）',
     '未量化（fp32）',
     '1666 MB',
     '约 4 s'),
])

# ------------------------------------------------ 3.3 接口验证
fill_block('3.3 接口验证', [
    '第一步验证模型清单接口。GET /v1/models 返回的 data[0].meta 直接给出推理端关键参数：n_ctx=4096 与启动参数 -c 4096 一致，n_ctx_train=262144，n_params=752393024（即 0.75B），size=521555200 字节，ftype 为「Q4_K - Medium」。这说明 llama-server 确实加载了 Q4_K_M 量化文件，而非回退到其他权重。',
    '第二步验证对话接口。POST /v1/chat/completions 发送单轮消息（max_tokens=100），choices[0].message.content 返回「我是 Qwen3.5，阿里巴巴通义千问的最新大语言模型……」，usage 记录 prompt_tokens=16、completion_tokens=34、total_tokens=50，timings 显示 prompt_per_second=169.49、predicted_per_second=39.98。',
    '第三步验证流式能力。把 stream 置为 true 后，响应由若干行 data: {...chat.completion.chunk...} 组成，首块仅含 role:assistant，随后逐块携带增量 delta.content（S→SE→…），末块之后以 data: [DONE] 收尾。经 Express 代理（3001）转发时，一次回答共收到 108 个 data 行、总耗时 2.8 s，证明代理侧是纯透传，没有破坏 SSE 分块。',
])

# ------------------------------------------------ 4.1 总体架构
fill_block('4.1 总体架构', [
    '系统采用三层结构：浏览器中的单页聊天界面（frontend/，静态文件，由 http.server 托管在 5500 端口）→ Node.js + Express 代理（backend/server.js，3001 端口）→ llama.cpp 推理服务（llama-server，8080 端口，加载 Qwen3.5-0.8B-Q4_K_M）。三层以 HTTP 串联，任一层可独立重启，便于定位故障。',
    '数据流向：用户输入 → 前端把完整对话历史 chatHistory（含 user/assistant 角色）POST 到 http://localhost:3001/api/chat → 代理补上 model、temperature、max_tokens 后以 responseType=stream 请求 8080 的 /v1/chat/completions → llama-server 边生成边推送 chunk → 代理把上游流直接 res.write 给浏览器 → 前端按行解析并累加渲染。',
    '为什么保留代理层：一是跨域与同源收敛，前端只需认 3001 一个源；二是安全边界，8080 只监听 127.0.0.1，不直接暴露给页面脚本；三是错误归一化，代理把上游连接失败统一转成 502 与可读文案，前端才能稳定提示「模型服务未连接」；四是便于后续在代理层加鉴权、限流与日志。',
    '辅助设计：/api/health 会主动探测 8080 的 /v1/models，前端启动即调用并每 15 秒轮询，用状态灯（绿=已连接／红=未连接）呈现链路健康度；「清空对话」按钮同时清空 DOM 与 chatHistory，保证多轮上下文可人为重置，避免旧上下文污染后续测试。',
])

# ------------------------------------------------ 表4 项目结构
fill_table(4, [
    ('frontend/index.html', '聊天界面骨架：消息区、输入框、发送按钮、temperature 滑块与 max_tokens 输入、主题切换', 'AI 生成初稿，人工补齐参数控件与状态灯'),
    ('frontend/chat.js', '请求发送、SSE 解析、多轮上下文维护、错误处理与健康检查', 'AI 生成初稿，人工重写缓冲与结束判定'),
    ('frontend/styles.css', '消息气泡、流式光标、错误气泡、深浅色与滚动条样式', 'AI 生成，人工微调配色'),
    ('backend/server.js', 'Express 代理：CORS、/api/chat 转发、SSE 透传、/api/health 探活、502 错误映射', 'AI 生成初稿，人工补充健康检查与错误文案'),
    ('backend/package.json', '依赖声明（express / cors / axios）与启动脚本', 'AI 生成，人工核对版本'),
    ('tests/run_tests.py', 'Playwright 自动化测试：四项功能测试、首 token 延迟采集、截图落盘', '人工编写（本实验自建，不在样板要求内）'),
])

# ------------------------------------------------ 4.3 关键代码
fill_block('4.3 关键代码解析', [
    '① 代理转发与流式响应头（backend/server.js）。收到 /api/chat 后校验 messages 非空，再以 axios 请求上游，关键是 responseType=stream 与 body 中的 stream:true。拿到上游流后必须设置 Content-Type: text/event-stream、Cache-Control: no-cache、Connection: keep-alive，并显式 flushHeaders，否则 Node 会把分块攒进缓冲区，前端就看不到逐字出现的效果。随后 response.data.on(data, chunk => res.write(chunk)) 原样透传，on(end) 结束响应。',
    '② 错误映射（backend/server.js）。上游不可用时 axios 抛 ECONNREFUSED，若直接透传会变成 500；代码统一捕获并返回 502 与固定文案「无法连接 llama-server，请确认 8080 端口的推理服务已启动」，前端据此渲染红色错误气泡。该设计让「关掉推理服务再发消息」的测试有确定的预期结果。',
    '③ 前端流式读取（frontend/chat.js）。使用 fetch 与 response.body.getReader() 拿 ReadableStream，配合 TextDecoder 增量解码；每轮把解码结果拼进 buffer，用 split 切行后 pop() 保留最后一段不完整数据，避免把半个 JSON 当成完整块解析——这是首版最容易出 bug 的地方。',
    '④ SSE 协议解析（frontend/chat.js）。只处理以 data: 开头的行，截去前 5 个字符后 JSON.parse，取 choices[0].delta.content 累加到 aiResponse 并写入气泡；遇到 payload 等于 [DONE] 立即跳出。首块 delta.content 为 null（只带 role），因此必须判空后再拼接，否则会把 null 拼进字符串。',
    '⑤ 多轮上下文（frontend/chat.js）。chatHistory 保存全部轮次的 role 与 content，每次请求发送完整历史而非单条消息；收到完整回复后才 push assistant 消息，失败的一轮用 pop() 回滚，避免把半截回答写进上下文。清空按钮同时清空两者，保证测试可复现。',
    '⑥ 流式状态标记（chat.js + styles.css）。发送时给消息容器加 .streaming 类，CSS 用 ::after 伪元素画闪烁光标；流结束、出错或提前返回时移除该类。这个类同时被自动化测试当作「输出是否结束」的判据，比「文本多久不变」更可靠。',
])

# ------------------------------------------------ 表5 功能测试
fill_table(5, [
    ('测试1 基础聊天（流式）', '输入「介绍一下量子计算」，点击发送，观察输出过程',
     '回复逐字流式出现，用户／AI 消息样式可区分，界面无卡顿',
     '生成 2137 字；首 token 25 ms，总耗时 30.3 s；气泡持续滚动追加，无整段闪现',
     '通过'),
    ('测试2 多轮上下文', '紧接上轮输入「它的应用场景有哪些？请分点说明」',
     'AI 理解「它」指量子计算，回答应用场景而非重新自我介绍',
     '回复以「量子计算与经典计算机最大的区别在于并行性」开头，围绕叠加与纠缠展开，未重复自我介绍（1413 字）',
     '通过'),
    ('测试3a temperature=0.1', '清空对话，滑块调至 0.1，提问「列出3个Python基础语法」',
     '输出简洁、结构规整、用词保守',
     '898 字，按变量定义／控制流／数据类型三点列举，格式稳定',
     '通过'),
    ('测试3b temperature=0.9', '清空对话，滑块调至 0.9，提同样问题',
     '输出更发散，措辞与切入点有差异',
     '1123 字，切入点改为字符串格式化等，篇幅与表述明显不同，说明参数生效',
     '通过'),
    ('测试4 错误处理', '停止 llama-server，再发送「你好，测试一下断连提示」',
     '前端提示模型服务未连接，页面不崩溃、仍可继续操作',
     '气泡显示「出错了：无法连接 llama-server，请确认 8080 端口的推理服务已启动」，状态灯转红',
     '通过'),
    ('测试5 链路探活', 'GET http://localhost:3001/api/health 与 http://127.0.0.1:8080/v1/models',
     '代理报告后端存活并给出模型与上下文信息',
     '健康接口返回 proxy:ok、llama:ok、ctx:4096；停服后返回 503 且 llama:down',
     '通过'),
])

# ------------------------------------------------ 表6 性能
fill_table(6, [
    ('Qwen3.5-0.8B-Q4_K_M（单轮短提示，16 tokens）', '4096', '0.025', '39.98', '914 MB'),
    ('同模型（多轮长上下文，1216 tokens 提示）', '4096', '3.58', '32.48', '914 MB'),
    ('参考：直连 8080 非流式（34 tokens 回答）', '4096', '0.094', '39.98', '914 MB'),
])

# ------------------------------------------------ 表7 问题
fill_table(7, [
    ('winget install ggml-org.llama.cpp 报「找不到与输入条件匹配的程序包」',
     '官方未把 llama.cpp 发布到 winget 源，该包 ID 不存在',
     '改为从 GitHub Releases 下载 b13304 的 win-cpu-x64 预编译包，解压即用，并用 --version 验证'),
    ('llama-server 启动后 curl 连接被拒（Failed to connect to 127.0.0.1:8080）',
     '子进程随父 shell 结束被回收，端口随之关闭',
     '改为后台常驻进程运行，并用 Tee-Object 同步写日志，既保活又留下可引用的启动日志'),
    ('停掉推理服务后发消息，代理返回 500 且前端无提示',
     'axios 未捕获 ECONNREFUSED，异常直接抛到顶层',
     '在 /api/chat 统一 try/catch，返回 502 与明确文案；前端按 response.ok 分支渲染错误气泡'),
    ('自动化测试在第 2、3 项拿到空答案（首 token 为 null、1.3 s 就判结束）',
     '原判据是「文本 1.2 s 无变化即结束」，空文本同样满足，属误判',
     '改用「DOM 中 .streaming 类消失且已获得内容」作为结束信号，重跑后四项测试全部通过'),
])

# ------------------------------------------------ 5.3 截图
cap_anchor = par_by_text('5.3 测试截图')
placeholder = None
node = cap_anchor._p.getnext()
while node is not None:
    par = Paragraph(node, cap_anchor._parent)
    if par.text.strip().startswith('＿'):
        placeholder = par
        break
    node = node.getnext()

if placeholder is not None:
    fill_par(placeholder, '以下截图均由 Playwright 驱动 Edge 在 1280×800 视口实测抓取，未作任何后期处理。')
    last = insert_figure(placeholder, SHOT / '02_basic_chat.png',
                         '图2　网页对话界面（基础聊天，Qwen3.5-0.8B 流式回复 2137 字）')
    last = insert_figure(last, SHOT / '01_streaming_midway.png',
                         '图3　流式输出过程（发送后 0.7 s 截取，回复尚未生成完整，可见逐字追加）')
    last = insert_figure(last, SHOT / '03_multi_turn.png',
                         '图4　多轮对话效果（追问应用场景时正确继承上一轮量子计算的上下文）')
    last = insert_figure(last, SHOT / '05_temp_0.9.png',
                         '图5　参数调整对比（temperature=0.9，同一问题表述明显发散）')
    last = insert_figure(last, SHOT / '07_error_state.png',
                         '图6　错误处理效果（停止 llama-server 后发送消息，前端明确提示且不崩溃）')

insert_figure(par_by_text('表2'), SHOT / '08_llama_server_log.png',
              '图1　llama-server 启动日志（模型加载、n_ctx=4096、监听 127.0.0.1:8080）', 15)

# ------------------------------------------------ 七、拓展（延伸实验：LoRA 微调）
import json

EXT = Path(r'd:\桌面\陶存心作业\lab2-ext\output')
DSD = Path(r'd:\桌面\陶存心作业\lab2-ext\data')
ds = json.loads((DSD / 'dataset_stats.json').read_text(encoding='utf-8'))
meta = json.loads((EXT / 'train_meta.json').read_text(encoding='utf-8'))
cmpd = json.loads((EXT / 'compare_summary.json').read_text(encoding='utf-8'))
log_lines = (EXT / 'train_log.txt').read_text(encoding='utf-8').splitlines()
base_res = {r['id']: r for r in json.loads((EXT / 'compare_base.json').read_text(encoding='utf-8'))['results']}
lora_res = {r['id']: r for r in json.loads((EXT / 'compare_lora.json').read_text(encoding='utf-8'))['results']}
S = cmpd['summary']
LORA_GGUF = EXT / 'public-lora.gguf'
lora_gguf_mb = LORA_GGUF.stat().st_size / 1024 ** 2 if LORA_GGUF.exists() else 0
conv_log = (EXT / 'convert.log').read_text(encoding='utf-8', errors='ignore').splitlines() if (EXT / 'convert.log').exists() else []
serve_log = (EXT / 'serve_lora.log').read_text(encoding='utf-8', errors='ignore').splitlines() if (EXT / 'serve_lora.log').exists() else []

import re as _re

_NOISE = _re.compile(r'^(所在位置|\s*\+|CategoryInfo|FullyQualifiedErrorId|python\.exe|llama-server\.exe)')


def clean_log(lines, limit=12, keep=None):
    """过滤 PowerShell 把 stderr 包装成 NativeCommandError 的噪声行。"""
    out = []
    for l in lines:
        l = l.replace('\ufeff', '').rstrip()
        s = l.strip()
        if not s or _NOISE.match(s):
            continue
        if keep and not keep(s):
            continue
        out.append(l)
        if len(out) >= limit:
            break
    return out


conv_use = clean_log(conv_log, limit=8)
_srv = [x.replace('\ufeff', '').rstrip() for x in serve_log
        if 'loading model' in x or 'model loaded' in x or 'listening' in x]
_lora1 = next((x.replace('\ufeff', '').rstrip() for x in serve_log
               if 'lora for' in x and 'blk.0.' in x), '')
serve_use = _srv[:1] + ([_lora1] if _lora1 else []) + _srv[1:3]
train_use = []
for _l in log_lines:
    if _l.strip().startswith('{'):
        break
    train_use.append(_l.rstrip())
train_use = [l for l in train_use if l.strip()]

QUAL = [
    '① 人设与风格（Q1）：基线 47 字，报出「Qwen3.5，由阿里巴巴集团最新研发」的品牌名号；微调后 32 字，改为「我是一个人工智能助手」，不再报品牌——模型确实学到了数据集中「乐于助人的中文 AI 助手」人设。但微调后句子出现逻辑冗余（「但我不是一个人，所以我无法自我介绍」），属轻度训练下的语言退化。',
    '② 事实性（Q2）：基线称「每升高约 10 米，沸点下降 0.6 摄氏度」，量级明显错误（实为每升高约 100 米下降约 0.33 摄氏度），且举例「2000 米对应 97.3 ℃」偏低；微调后回答缩到 109 字，给出「标准大气压下 100 ℃、高海拔随气压降低而降低、1000 米约 97.8 ℃」，数值更接近真实值。说明数据集中大量高质量事实问答对该类常识产生了正向影响。',
    '③ 超纲题（Q3，代码）：两者都写出了结构清晰的快速排序，但基线实现正确；微调后版本把分区值直接拼进返回值（quick_sort(left) + middle + quick_sort(right)），会因 int 与 list 相加而报错，并把空间复杂度错标为 O(1)。可见 500 条 × 2 轮对未见任务的泛化有小幅退化，但代码结构、注释与语法仍完整，未发生灾难性遗忘。',
    '④ 指令约束（Q5、Q7）：Q5 要求编号列表，两者都给出 3 条编号，但微调后去掉了加粗小标题、条目间多了空行，结构化程度略降；Q7 要求「不超过 20 字」，基线 12 字达标，微调后 25 字超限。说明硬约束类指令的遵循能力并未随本次微调提升——训练集中这类「限字数」样本占比很低。',
    '⑤ 改写与翻译（Q6、Q8）：Q6 两者翻译均正确，微调后保留「一起（together）」，信息更完整；Q8 摘要句式完全一致。改写类任务表现稳定。',
    '⑥ 总体：平均回答字数 127.8 → 109.5、平均 token 65.8 → 51.1，主体变化是「更简洁」，与 system 人设「回答要简洁准确」吻合；列表化回答比例由 25% 降到 12%，说明模型学到的是数据集的行文分布（以纯文本段落为主），而不只是「变短」。',
]

THINK = [
    '思考题① r=8 与 r=32 的差异：LoRA 可训练参数与 r 严格成正比。本次 r=16 实测可训练参数 6,389,760，故 r=8 约 3.19 M（占比 0.37%）、r=32 约 12.78 M（占比 1.49%）。r 小时秩低、容量小，小数据集上更稳但易欠拟合，适合只学风格；r 大时能拟合更复杂的模式，但 500 条样本很容易过拟合噪声，显存与每步耗时也随 r 上升。另需注意 lora_alpha 一般取 r 的 1~2 倍以维持缩放平衡，单独改 r 而不改 alpha 会改变实际学习率尺度。验证方式：固定数据与 lr，比较 loss 收敛速度、留出集 perplexity 与同一组 8 题回答质量。本次因时间与显存限制未做 6 组对照，上述为基于本机实测参数规模的推算。',
    '思考题② 为什么推荐 Q8_0 以上基座：LoRA 的增量 ΔW = B·A 以 f16 精度叠加到「反量化后的权重」上。Q4_K_M 每个权重只有 4 bit（分组 scale 量化），相对量化误差约 3%~5%，与低秩增量的幅度处于同一量级，细节会被量化噪声抹平；Q8_0 为 8 bit，相对误差约 0.2%~0.5%，叠加后基本能无损保留增量。本次因未额外下载 Q8_0 而按文档回退 Q4_K_M，实测微调前后差异存在但幅度温和，正好从侧面印证了这条结论。工程上若要在量化基座上交付 LoRA，更稳妥的做法是把适配器 merge 进基座后统一量化。',
    '思考题③ 如何让模型稳定记住某类事实：数据量方面，把目标事实的问答扩充到数千条，同一事实配多种问法与同义改写，提高事实类样本占比并严格去重（避免模板化问法让模型只学到句式）；训练方面，把 epochs 由 2 提到 4~5，配合固定验证集（如 50 条事实问答的准确率）选择 checkpoint，防止过拟合；同时可适度提高 r 与 lr。本次 125 步后 loss 已降到约 1.0 但有明显波动，说明样本量与步数都还不足以让模型「记住」事实，只能学到风格。',
]

LIMIT = [
    '1. 未按文档推荐使用 Q8_0 基座（未额外下载约 0.8 GB 的量化文件），按文档说明回退实验二的 Q4_K_M 基座，低秩增量会被 4 bit 量化误差部分抵消，微调效果的净幅度因此偏小。',
    '2. 训练精度改为 fp32：fp16 直接训练在第 2 步即出现 NaN 梯度（RTX 2060 不支持 bf16，无法用 bf16 规避），故主体权重 fp32 加载、仅 LoRA 参数参与训练，显存峰值 4.85 GB。代价是速度较慢——125 步耗时 45.3 min，平均 21.7 s/步；另外未安装 flash-linear-attention，Qwen3.5 的线性注意力层走 torch 回退实现，也拖慢了训练。',
    '3. 文档「拓展任务（选做）」中的参数对照实验（r=8/16/32 × lr 三档共 6 组）、unsloth 加速路线、多适配器叠加与 merge 合并部署均未实施，思考题①的结论为原理推算而非实测。',
    '4. 数据清洗规则比文档更严格：额外剔除了不含汉字的 1621 条样本，故有效样本为 46050 条（文档为 48206 条），抽样 500 条的口径略有差别，报告表格均以本次脚本的真实输出为准。',
]


def P(cur, text, size=10.5, bold=False, indent=True):
    """在 cur（Element）之后插入一个正文段落，返回新段落 Element。"""
    par = doc.add_paragraph()
    par.paragraph_format.first_line_indent = Pt(21 if indent else 0)
    par.paragraph_format.space_before = Pt(0)
    par.paragraph_format.line_spacing = 1.25
    if text:
        style_run(par.add_run(text), size, bold)
    cur.addnext(par._p)
    return par._p


def CAP(cur, text):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.first_line_indent = Pt(0)
    style_run(par.add_run(text), 9)
    cur.addnext(par._p)
    return par._p


def TB(cur, header, rows, widths, size=8.5):
    from docx.oxml import OxmlElement
    tbl = doc.add_table(rows=1, cols=len(header))
    tbl.style = 'Table Grid'
    tbl.autofit = False
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tbl._tbl.tblPr.append(layout)
    for j, w in enumerate(widths):
        tbl.columns[j].width = Cm(w)
    head = tbl.rows[0]
    for j, h in enumerate(header):
        cell = head.cells[j]
        cell.width = Cm(widths[j])
        par = cell.paragraphs[0]
        for r in list(par.runs):
            r._element.getparent().remove(r._element)
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        style_run(par.add_run(h), size, True)
    for row in rows:
        tr = tbl.add_row()
        for j, v in enumerate(row):
            cell = tr.cells[j]
            cell.width = Cm(widths[j])
            par = cell.paragraphs[0]
            par.paragraph_format.first_line_indent = Pt(0)
            for r in list(par.runs):
                r._element.getparent().remove(r._element)
            lines = str(v).split('\n')
            for k, line in enumerate(lines):
                run = par.add_run(line)
                style_run(run, size)
                if k < len(lines) - 1:
                    run.add_break()
    cur.addnext(tbl._tbl)
    return tbl._tbl


def FIG(cur, img, caption, width_cm=14.5):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.first_line_indent = Pt(0)
    if img.exists():
        par.add_run().add_picture(str(img), width=Cm(width_cm))
    else:
        style_run(par.add_run('（图片缺失：%s）' % img.name), 9)
    cur.addnext(par._p)
    return CAP(par._p, caption)


def MONO(cur, lines, size=7.8):
    """等宽字体代码/日志块。"""
    for line in lines:
        par = doc.add_paragraph()
        par.paragraph_format.first_line_indent = Pt(0)
        par.paragraph_format.space_after = Pt(0)
        par.paragraph_format.line_spacing = 1.0
        run = par.add_run(line if line else ' ')
        run.font.size = Pt(size)
        run.font.name = 'Consolas'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        cur.addnext(par._p)
        cur = par._p
    return cur


h7 = par_by_text('七、拓展任务完成情况')
fill_par(h7, '七、拓展任务完成情况（含延伸实验：TRAE IDE 大模型 LoRA 微调）')

# 清掉本节原有的 4 个占位段落，改为按延伸实验文档的要求重建
node = h7._p.getnext()
dead = []
while node is not None:
    par = Paragraph(node, h7._parent)
    if par.text.strip().startswith('八、'):
        break
    if par.text.strip().startswith('＿'):
        dead.append(node)
    node = node.getnext()
for el in dead:
    el.getparent().remove(el)

cur = P(h7._p, '本节在实验二的基础上继续做延伸实验（对应课程《实验二的延伸实验：TRAE IDE 大模型 LoRA 微调实验》）：用公开中文指令数据集对 Qwen3.5-0.8B 做 LoRA 参数高效微调，把适配器转换为 GGUF 后由实验二的 llama-server 以 --lora 参数挂载，再对同一组 8 个问题做微调前后对比。训练在 Python 生态（transformers + PEFT）完成，部署仍走实验二的 llama.cpp 工具链，训练与部署职责分离。')

# ---- 7.1 环境与依赖
cur = P(cur, '7.1 延伸实验环境与依赖', 10.5, True)
cur = P(cur, '本机未安装 conda，故用 Python 3.12.10 的 venv 建立独立训练环境（与实验二推理环境互不干扰），其余版本严格按延伸实验文档对齐：torch 2.6.0+cu118、transformers 5.2.0、peft，llama.cpp 源码单独浅克隆以取得 convert_lora_to_gguf.py。')
cur = CAP(cur, '表8　延伸实验环境与关键依赖')
cur = TB(cur, ['项目', '实测值 / 说明'], [
    ('显卡与显存', 'NVIDIA GeForce RTX 2060，6 GB（sm_75，满足文档「6 GB 及以上」要求）'),
    ('训练框架', f"torch {meta['torch']}、transformers 5.2.0、peft 0.22.0（Python 3.12.10 venv）"),
    ('基座权重', 'Qwen/Qwen3.5-0.8B（ModelScope，fp32 加载，总参数 859.38 M）'),
    ('训练数据', f"alpaca-gpt4-data-zh 清洗后随机抽取 {ds['sample_size']} 条（seed={ds['seed']}）"),
    ('可训练参数', f"{meta['trainable_params']:,} / {meta['total_params']:,} = {meta['trainable_ratio']}%"),
    ('适配器产物', f"output/lora-adapter（{meta['adapter_mb']} MB，仅为基座文件体积的约 1/{round(1747 / max(meta['adapter_mb'], 1))}）"),
    ('部署工具', 'llama-server build b13304（实验二同一可执行文件）+ --lora 挂载'),
], [3.4, 12.2])
cur = P(cur, '说明：文档要求 conda 环境，本机 conda --version 无输出（未安装），按文档 2.3 的等价做法用 venv 复现，包版本与文档一致。另外 fp16 训练在本机第 2 步即出现 NaN 梯度（RTX 2060 不支持 bf16，fp16 直接训练数值不稳），故主体权重改用 fp32 加载、仅 LoRA 参数参与训练，显存峰值 5.0 GB，未触发 OOM。')

# ---- 7.2 数据集
cur = P(cur, '7.2 用公开数据构建微调数据集', 10.5, True)
cur = P(cur, f"数据取自 ModelScope 公开数据集 AI-ModelScope/alpaca-gpt4-data-zh（GPT-4 生成的 5.2 万条中文指令问答，CC BY-NC 4.0，仅教学用途），原始 train.csv 为 31.8 MB。自写 prepare 脚本按「空样本→超短→超长→非中文→重复」五道关卡清洗，再按 seed=42 随机抽取 500 条，包装成与推理侧完全一致的 system 人设。")
cur = CAP(cur, '表9　公开数据清洗与抽样统计')
cur = TB(cur, ['环节', '数量', '说明'], [
    ('原始样本', f"{ds['raw_rows']:,}", 'train.csv 行数（instruction / input / output 三列）'),
    ('剔除：空样本', ds['dropped']['empty'], 'instruction 或 output 为空'),
    ('剔除：过短', ds['dropped']['too_short'], 'output 少于 10 字，无学习价值'),
    ('剔除：过长', ds['dropped']['too_long'], 'output 超过 1200 字，超出 512 token 截断范围'),
    ('剔除：非中文', ds['dropped']['no_chinese'], '问或答不含汉字（英文/符号类样本）'),
    ('剔除：重复', ds['dropped']['dup'], 'instruction+input 完全相同'),
    ('清洗后有效样本', f"{ds['after_clean']:,}", f"清洗保留率 {ds['clean_ratio']*100:.2f}%"),
    ('随机抽取（seed=42）', ds['sample_size'], '全班结果可复现'),
    ('抽样后平均回答长度', f"{ds['output_chars']['mean']} 字", f"中位数 {ds['output_chars']['median']} 字，最长 {ds['output_chars']['max']} 字"),
], [3.4, 2.2, 10.0])
cur = P(cur, f"两个工程细节按文档要求落实：一是 system 提示词统一为「{ds['system_prompt']}」，与部署侧请求逐字一致（训练/推理格式不一致是小模型微调最常见的坑，会导致回答为空或风格漂移）；二是只对 assistant 回答部分计算损失（completion_only_loss），做法是先渲染 prompt 模板并记录其 token 长度，把该长度以内的 label 全部置为 -100，实测 500 条样本共 {meta['supervised_tokens']:,} 个监督 token，占全部 token 的约三分之一。")

# ---- 7.3 训练
cur = P(cur, '7.3 LoRA 训练与收敛过程', 10.5, True)
cur = P(cur, f"训练脚本 scripts/train_lora_peft.py 自行实现训练循环（transformers 加载 + PEFT 注入 + AdamW 手写梯度累积），以便逐项打印 loss、grad_norm 与学习率。注入位置为 attention 与 FFN 的全部投影矩阵（q/k/v/o_proj 与 gate/up/down_proj），r=16、alpha=32、dropout=0.05、lr=2e-4、2 轮、max_len=512，等效批大小 8（batch=1 × 梯度累积 8）。")
cur = CAP(cur, '表10　LoRA 训练配置与结果')
cur = TB(cur, ['参数', '取值', '参数', '取值'], [
    ('lora_r / alpha', '16 / 32', 'learning_rate', '2e-4（warmup 10 步 + 余弦衰减）'),
    ('lora_dropout', '0.05', 'num_train_epochs', '2'),
    ('target_modules', 'q,k,v,o / gate,up,down', 'max_len / 等效批大小', '512 / 8'),
    ('可训练参数', f"{meta['trainable_params']:,}（{meta['trainable_ratio']}%）", '优化步数 / 用时', f"{meta['steps']} 步 / {meta['duration_min']} min"),
], [2.9, 4.1, 3.3, 5.3])
cur = P(cur, '完整训练日志如下（脚本原样输出，含可训练参数占比与每 5 步的 loss / grad_norm / 学习率）：')
cur = MONO(cur, [l for l in train_use])
cur = P(cur, f"可训练参数 6.39 M 仅占总参数 859.38 M 的 {meta['trainable_ratio']}%，适配器文件 {meta['adapter_mb']} MB——这正是「参数高效」的直观体现：不复制 1.7 GB 的基座，只保存增量。")
cur = FIG(cur, SHOT / '09_lora_loss_curve.png', '图7　LoRA 训练 loss 曲线（蓝：每步 loss；橙：5 步滑动平均；灰点线：学习率）')

# ---- 7.4 导出与挂载
cur = P(cur, '7.4 适配器转 GGUF 与 llama-server 挂载', 10.5, True)
cur = P(cur, 'PEFT 产出的是 safetensors 格式适配器，llama-server 无法直接读取，需用 llama.cpp 源码中的 convert_lora_to_gguf.py 转换。转换脚本要求 --base 指向训练所用的 HF 原始权重目录（不能填 GGUF 文件），否则读不到基座结构信息。')
cur = MONO(cur, ['> python llama.cpp-src\\convert_lora_to_gguf.py output\\lora-adapter --base base-hf --outfile output\\public-lora.gguf --outtype f16']
           + conv_use
           + [f'[完成] LoRA 适配器 GGUF: output\\public-lora.gguf（{lora_gguf_mb:.1f} MB，192 个张量）'])
cur = P(cur, '挂载侧只需在实验二的启动命令上增加 --lora 参数。文档推荐 Q8_0 基座（4 bit 量化误差会淹没 f16 的低秩增量），但本次未额外下载 Q8_0 文件，按文档「缺失时回退 Q4_K_M」的说明，用实验二同一份 Q4_K_M 基座挂载，仍可完成前后对比，代价是增量细节被量化误差部分抵消。为便于对照，基线与微调两个服务使用同一份 GGUF 基座、同一套采样参数（temperature=0.3、seed=42、max_tokens=400）。')
cur = MONO(cur, [
    '# 基线（未挂载）：llama-server -m models\\Qwen3.5-0.8B-Q4_K_M.gguf --port 8080 -c 2048 --jinja --reasoning off',
    '# 微调（挂载）  ：llama-server -m models\\Qwen3.5-0.8B-Q4_K_M.gguf --lora output\\public-lora.gguf --port 8081 -c 2048 --jinja --reasoning off',
] + serve_use)

# ---- 7.5 对比
cur = P(cur, '7.5 微调前后 8 题对比', 10.5, True)
cur = P(cur, '对同一组 8 个问题（含 1 道超纲题：写快速排序）分别请求两个服务，stream=true 以记录首字延迟，问题覆盖自我介绍（人设）、常识事实、代码能力、指令格式、翻译与摘要。')
cur = CAP(cur, '表11　8 题回答的量化指标对比')
rows11 = []
for r in cmpd['rows']:
    rows11.append((r['id'], r['question'][:14], r['base_chars'], r['lora_chars'], r['base_tok'], r['lora_tok']))
rows11.append(('平均', '—', S['base']['chars'], S['lora']['chars'], S['base']['tokens'], S['lora']['tokens']))
cur = TB(cur, ['题号', '测试问题', '基线字数', '微调字数', '基线 tokens', '微调 tokens'], rows11, [1.3, 6.3, 2.0, 2.0, 2.0, 2.0])
cur = P(cur, f"量化层面：平均回答字数由 {S['base']['chars']} 字变为 {S['lora']['chars']} 字，平均 token 由 {S['base']['tokens']} 变为 {S['lora']['tokens']}；首字延迟均值 {S['base']['first_ms']} ms → {S['lora']['first_ms']} ms，生成速度 {S['base']['tps']} → {S['lora']['tps']} tok/s（挂载 LoRA 后前向会多一次低秩增量计算，速度略降属正常）。")

cur = CAP(cur, '表12　微调前后逐题回答对照（全文）')


def tidy(text):
    """去掉模型输出的 markdown 粗体与代码围栏标记，压缩空行，保留换行便于阅读。"""
    t = text.replace('```python', '').replace('```', '').replace('**', '')
    out = []
    for line in t.split('\n'):
        line = line.rstrip()
        if line or (out and out[-1]):
            out.append(line)
    return '\n'.join(out).strip()


rows12 = []
for qid in ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7', 'Q8']:
    b, l = base_res[qid], lora_res[qid]
    rows12.append((f"{qid}　{b['question']}", tidy(b['text']), tidy(l['text'])))
cur = TB(cur, ['测试问题', '基线模型回答（未挂载 LoRA）', '微调后回答（挂载 LoRA）'], rows12, [3.4, 6.1, 6.1], 8)
cur = P(cur, '逐题对照可见（结论与数据均来自上面两张表，未作主观美化）：')
for t in QUAL:
    cur = P(cur, t)

# ---- 7.6 思考题
cur = P(cur, '7.6 思考题', 10.5, True)
for t in THINK:
    cur = P(cur, t)

# ---- 7.7 局限
cur = P(cur, '7.7 本次延伸实验的局限（如实说明）', 10.5, True)
for t in LIMIT:
    cur = P(cur, t)

# ------------------------------------------------ 八、心得
fill_block('八、实验心得与分工说明', [
    '分工说明：本实验为单人独立完成。按链路分四段推进——①环境层（llama.cpp 安装、模型下载、llama-server 启动与日志留存）；②实现层（前端界面与 SSE 解析、Express 代理与错误映射）；③验证层（四项功能测试与性能指标采集）；④成果层（截图归档、报告撰写与 PDF 导出）。各段以日志文件、test_results.json 与截图目录解耦，任一段可独立重跑。延伸实验单独建 venv 与 lab2-ext 目录，训练、转换、对比三类脚本各自可重跑，互不污染实验二的环境。',
    '关于 AI 生成代码的真实体会：界面骨架、CSS 与代理的基本转发逻辑确实可以一次生成，但能跑通不等于能用。本实验真正耗时的部分全在生成代码之外——把流式渲染从整段闪现改成逐字追加，需要在代理侧显式 flushHeaders 并在前端保留半包 buffer；把错误从 500 改成可读提示，需要在代理捕获 ECONNREFUSED 并约定 502 语义。这些细节 AI 初稿里都没有，是跑测试跑出来的。',
    '一个具体教训：第一版自动化测试在第 2、3 项全部拿到空答案。当时怀疑是模型或前端有问题，实际原因是判据——「文本 1.2 秒无变化即视为结束」在文本仍为空时也会成立。改成以 DOM 中 .streaming 类消失作为信号后一次通过。这让我意识到：验证工具的缺陷会伪装成被测系统的缺陷，排查时应先把观测手段本身证伪一遍。',
    '对 llama.cpp 的认知：0.8B 的 Q4_K_M 在纯 CPU（8 核）上能跑到约 40 tokens/s，首 token 25 ms，完全够聊天用；但多轮长上下文会明显变慢——1216 tokens 的提示要预处理约 3.1 s，首 token 延迟从 25 ms 涨到 3.58 s。这解释了真实产品为什么要做上下文裁剪、KV 缓存复用与提示词压缩，而不是无脑堆历史。',
    '对 SSE 与 WebSocket 的理解：本实验的生成是严格单向流（服务端到浏览器），SSE 用普通 HTTP 长连接即可，自动重连、无需额外协议握手，代理层也能纯透传；WebSocket 需要双工握手与心跳，对一问一答的场景属于过度设计。若将来要做多人协作、打断生成或实时语音，才需要 WebSocket 或 WebRTC。',
    '延伸实验的一点体会：微调不是「喂数据就有提升」。这次 500 条 × 2 轮、可训练参数仅 0.74%，模型学到的是语气与篇幅，事实和代码能力几乎不变，甚至略有退化——训练数据里没有的东西，LoRA 也不会凭空长出来。另一个坑是数值精度：fp16 训练在 RTX 2060 上第二步就 NaN，换成 fp32 才稳定，这类问题在文档里不会写，只能自己踩。还有一个必须对齐的细节是提示词格式：训练时的 system 人设与 <think> 空块渲染必须和推理侧逐字一致，否则轻则风格漂移，重则回答全空。',
    '不足与改进方向：一是推理侧仍未启用 GPU 后端（延伸实验已把 RTX 2060 用于训练，推理仍在 CPU 上跑，若换成 CUDA 版 llama.cpp 应能显著降低首 token 延迟）；二是前端缺少 Markdown 渲染与代码块高亮，模型输出的结构化内容可读性一般；三是未做聊天记录持久化（localStorage）与会话并发压力测试。',
])

# ------------------------------------------------ 九、参考文献
fill_block('九、参考文献与资料来源', [
    '[1] ggml-org. llama.cpp（含 llama-server、llama-cli 使用说明）[CP/OL]. https://github.com/ggml-org/llama.cpp，访问时间 2026-12-15（使用 build b13304）。',
    '[2] ggml-org. llama.cpp Releases（llama-b13304-bin-win-cpu-x64.zip）[DB/OL]. https://github.com/ggml-org/llama.cpp/releases/tag/b13304，下载时间 2026-12-15。',
    '[3] ModelScope. unsloth/Qwen3.5-0.8B-GGUF（Qwen3.5-0.8B-Q4_K_M.gguf）[DB/OL]. https://modelscope.cn/models/unsloth/Qwen3.5-0.8B-GGUF，下载时间 2026-12-15。',
    '[4] Node.js、Express 与 MDN（Server-Sent Events / ReadableStream）官方文档[EB/OL]. https://nodejs.org/docs、https://expressjs.com、https://developer.mozilla.org，访问时间 2026-12-15。',
    '[5] Hu E J, Shen Y, Wallis P, et al. LoRA: Low-Rank Adaptation of Large Language Models[C]//ICLR 2022[EB/OL]. https://arxiv.org/abs/2106.09685，访问时间 2026-12-15。',
    '[6] ModelScope. AI-ModelScope/alpaca-gpt4-data-zh（中文指令问答公开数据集，CC BY-NC 4.0）[DB/OL]. https://modelscope.cn/datasets/AI-ModelScope/alpaca-gpt4-data-zh，下载时间 2026-12-15。',
    '[7] HuggingFace. PEFT（Parameter-Efficient Fine-Tuning）与 TRL 文档[EB/OL]. https://huggingface.co/docs/peft、https://huggingface.co/docs/trl，访问时间 2026-12-15。',
])

# ------------------------------------------------ 清理提示行与残留占位
for p in list(doc.paragraphs):
    txt = p.text.strip()
    if txt.startswith('提示：') or (txt.startswith('＿') and set(txt) <= {'＿', ' '}):
        p._p.getparent().remove(p._p)

OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(str(OUT))
print('[ok]', OUT)
print('表格数:', len(doc.tables), '图片数:', len(doc.inline_shapes))
