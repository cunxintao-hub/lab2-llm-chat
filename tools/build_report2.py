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
set_cell(t0.rows[3].cells[3], '＿＿＿＿')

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
    ('硬件', 'AMD Ryzen 7 4800H（8 核）/ 16 GB 内存 / RTX 2060 4 GB', 'CPU 推理（未启用 GPU 后端）'),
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

# ------------------------------------------------ 七、拓展
fill_block('七、拓展任务完成情况', [
    '1. 链路的反向验证（对应思考题①）。额外做了「直连 8080」与「经 3001 代理」的对照：直连时前端需自行处理跨域，且上游报错时浏览器只能拿到不透明错误；走代理后错误被归一化为 502 与中文文案，前端可精确提示。这正是生产环境普遍保留代理层的直接原因（CORS 收敛、鉴权、日志、路由聚合）。',
    '2. 界面与体验优化。实现深浅色主题切换、消息气泡区分、流式闪烁光标、「清空对话」重置上下文，以及顶栏状态灯与 15 秒健康轮询——后者让「模型是否在线」从被动报错变成主动可见。',
    '3. 自动化验证。额外编写 tests/run_tests.py，用 Playwright 复现四项功能测试，自动采集首 token 延迟、总耗时与回复字数并落盘为 test_results.json；本报告表5、表6 的数据即由该脚本与 llama-server 日志交叉生成。',
    '4. 未完成项（如实说明）：模型切换与 --models-dir 多模型路由未实施；Q8_0 量化未下载实测，故表3 相关行标注为文档标称值；局域网访问（--host 0.0.0.0 与防火墙入站规则）因无第二台设备交叉验证未做实测，仅在 4.1 节说明原理。',
])

# ------------------------------------------------ 八、心得
fill_block('八、实验心得与分工说明', [
    '分工说明：本实验为单人独立完成。按链路分四段推进——①环境层（llama.cpp 安装、模型下载、llama-server 启动与日志留存）；②实现层（前端界面与 SSE 解析、Express 代理与错误映射）；③验证层（四项功能测试与性能指标采集）；④成果层（截图归档、报告撰写与 PDF 导出）。各段以日志文件、test_results.json 与截图目录解耦，任一段可独立重跑。',
    '关于 AI 生成代码的真实体会：界面骨架、CSS 与代理的基本转发逻辑确实可以一次生成，但能跑通不等于能用。本实验真正耗时的部分全在生成代码之外——把流式渲染从整段闪现改成逐字追加，需要在代理侧显式 flushHeaders 并在前端保留半包 buffer；把错误从 500 改成可读提示，需要在代理捕获 ECONNREFUSED 并约定 502 语义。这些细节 AI 初稿里都没有，是跑测试跑出来的。',
    '一个具体教训：第一版自动化测试在第 2、3 项全部拿到空答案。当时怀疑是模型或前端有问题，实际原因是判据——「文本 1.2 秒无变化即视为结束」在文本仍为空时也会成立。改成以 DOM 中 .streaming 类消失作为信号后一次通过。这让我意识到：验证工具的缺陷会伪装成被测系统的缺陷，排查时应先把观测手段本身证伪一遍。',
    '对 llama.cpp 的认知：0.8B 的 Q4_K_M 在纯 CPU（8 核）上能跑到约 40 tokens/s，首 token 25 ms，完全够聊天用；但多轮长上下文会明显变慢——1216 tokens 的提示要预处理约 3.1 s，首 token 延迟从 25 ms 涨到 3.58 s。这解释了真实产品为什么要做上下文裁剪、KV 缓存复用与提示词压缩，而不是无脑堆历史。',
    '对 SSE 与 WebSocket 的理解：本实验的生成是严格单向流（服务端到浏览器），SSE 用普通 HTTP 长连接即可，自动重连、无需额外协议握手，代理层也能纯透传；WebSocket 需要双工握手与心跳，对一问一答的场景属于过度设计。若将来要做多人协作、打断生成或实时语音，才需要 WebSocket 或 WebRTC。',
    '不足与改进方向：一是未启用 GPU 后端（本机 4 GB 显存可跑 CUDA 版，应能显著降低首 token 延迟）；二是前端缺少 Markdown 渲染与代码块高亮，模型输出的结构化内容可读性一般；三是未做聊天记录持久化（localStorage）与会话并发压力测试。',
])

# ------------------------------------------------ 九、参考文献
fill_block('九、参考文献与资料来源', [
    '[1] ggml-org. llama.cpp（含 llama-server、llama-cli 使用说明）[CP/OL]. https://github.com/ggml-org/llama.cpp，访问时间 2026-12-15（使用 build b13304）。',
    '[2] ggml-org. llama.cpp Releases（llama-b13304-bin-win-cpu-x64.zip）[DB/OL]. https://github.com/ggml-org/llama.cpp/releases/tag/b13304，下载时间 2026-12-15。',
    '[3] ModelScope. unsloth/Qwen3.5-0.8B-GGUF（Qwen3.5-0.8B-Q4_K_M.gguf）[DB/OL]. https://modelscope.cn/models/unsloth/Qwen3.5-0.8B-GGUF，下载时间 2026-12-15。',
    '[4] Node.js、Express 与 MDN（Server-Sent Events / ReadableStream）官方文档[EB/OL]. https://nodejs.org/docs、https://expressjs.com、https://developer.mozilla.org，访问时间 2026-12-15。',
])

# ------------------------------------------------ 清理提示行
for p in list(doc.paragraphs):
    if p.text.strip().startswith('提示：'):
        p._p.getparent().remove(p._p)

OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(str(OUT))
print('[ok]', OUT)
print('表格数:', len(doc.tables), '图片数:', len(doc.inline_shapes))
