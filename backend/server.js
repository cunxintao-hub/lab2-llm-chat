const express = require('express');
const cors = require('cors');
const axios = require('axios');

const app = express();
const PORT = 3001;
const LLAMA_URL = process.env.LLAMA_URL || 'http://127.0.0.1:8080/v1/chat/completions';

// 跨域配置（允许前端直接访问代理）
app.use(cors({ origin: '*' }));
app.use(express.json({ limit: '2mb' }));

// 健康检查：前端/测试脚本可用它判断代理与后端模型是否都活着
app.get('/api/health', async (req, res) => {
  try {
    const r = await axios.get(LLAMA_URL.replace('/v1/chat/completions', '/v1/models'), { timeout: 3000 });
    const m = r.data?.data?.[0];
    res.json({ proxy: 'ok', llama: 'ok', model: m?.id || '', ctx: m?.meta?.n_ctx || null });
  } catch (e) {
    res.status(503).json({ proxy: 'ok', llama: 'down', error: e.message });
  }
});

// 转发前端请求到 llama-server，并把 SSE 流原样透传
app.post('/api/chat', async (req, res) => {
  const { messages, temperature, max_tokens } = req.body || {};
  if (!Array.isArray(messages) || messages.length === 0) {
    return res.status(400).json({ error: 'messages 不能为空' });
  }

  try {
    const response = await axios.post(
      LLAMA_URL,
      {
        model: 'qwen3.5-0.8b',      // llama-server 接受任意模型名
        messages,
        stream: true,                // 启用 SSE 流式输出
        temperature: temperature ?? 0.7,
        max_tokens: max_tokens ?? 2048,
      },
      {
        responseType: 'stream',
        timeout: 120000,
        headers: { 'Content-Type': 'application/json' },
      }
    );

    res.setHeader('Content-Type', 'text/event-stream; charset=utf-8');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');
    res.setHeader('X-Accel-Buffering', 'no');
    res.flushHeaders?.();

    response.data.on('data', (chunk) => res.write(chunk));
    response.data.on('end', () => res.end());
    response.data.on('error', (err) => {
      console.error('[stream error]', err.message);
      res.write(`data: {"error":"${err.message}"}\n\n`);
      res.end();
    });
  } catch (error) {
    // 模型服务未启动时给出明确状态，前端据此提示“模型服务未连接”
    console.error('[chat error]', error.message);
    res.status(502).json({
      error: '无法连接 llama-server，请确认 8080 端口的推理服务已启动',
      detail: error.message,
    });
  }
});

app.listen(PORT, () => {
  console.log(`代理服务运行在 http://localhost:${PORT}`);
  console.log(`转发目标: ${LLAMA_URL}`);
});
