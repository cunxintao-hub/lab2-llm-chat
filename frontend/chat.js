// 后端代理地址（必须与 backend/server.js 的 PORT 一致）
const API_URL = 'http://localhost:3001/api/chat';
const HEALTH_URL = 'http://localhost:3001/api/health';

// 对话上下文：多轮对话的关键，每轮把完整历史一起发给模型
let chatHistory = [];
let sending = false;

const messageList = document.getElementById('message-list');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const tempSlider = document.getElementById('temperature');
const tempValue = document.getElementById('temperature-value');
const maxTokensInput = document.getElementById('max-tokens');
const statusDot = document.getElementById('status-dot');
const statusText = document.getElementById('status-text');

/* ---------------- 界面辅助 ---------------- */
function renderMessage(role, content = '') {
  const wrapper = document.createElement('div');
  wrapper.className = `message ${role}`;
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = content;
  wrapper.appendChild(bubble);
  messageList.appendChild(wrapper);
  messageList.scrollTop = messageList.scrollHeight;
  return bubble;
}

function setStatus(ok, text) {
  statusDot.className = `inline-block h-2.5 w-2.5 rounded-full ${ok ? 'bg-emerald-500' : 'bg-rose-500'}`;
  statusText.textContent = text;
}

/* ---------------- 健康检查 ---------------- */
async function checkHealth() {
  try {
    const r = await fetch(HEALTH_URL);
    const d = await r.json();
    if (r.ok && d.llama === 'ok') {
      setStatus(true, '已连接');
    } else {
      setStatus(false, '模型服务未连接');
    }
  } catch {
    setStatus(false, '代理服务未启动');
  }
}

/* ---------------- 核心：发送并流式接收 ---------------- */
async function sendMessage() {
  const text = userInput.value.trim();
  if (!text || sending) return;

  chatHistory.push({ role: 'user', content: text });
  renderMessage('user', text);
  userInput.value = '';

  sending = true;
  sendBtn.disabled = true;
  const bubble = renderMessage('assistant', '');
  bubble.parentElement.classList.add('streaming');

  let aiResponse = '';

  try {
    const response = await fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        messages: chatHistory,
        temperature: parseFloat(tempSlider.value),
        max_tokens: parseInt(maxTokensInput.value, 10),
      }),
    });

    if (!response.ok) {
      // 后端返回 502 表示 llama-server 没起来
      let detail = '模型服务未连接';
      try {
        const err = await response.json();
        detail = err.error || detail;
      } catch { /* 忽略解析错误 */ }
      throw new Error(detail);
    }

    // 解析 SSE 流：按行读取 data: 前缀，取 choices[0].delta.content
    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();            // 最后一段可能不完整，留到下一轮

      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed.startsWith('data:')) continue;   // SSE 数据行以 data: 开头
        const payload = trimmed.slice(5).trim();
        if (payload === '[DONE]') { buffer = ''; break; }   // 流结束标记

        try {
          const data = JSON.parse(payload);
          if (data.error) throw new Error(data.error);
          const delta = data.choices?.[0]?.delta?.content;
          if (delta) {
            aiResponse += delta;
            bubble.textContent = aiResponse;
            messageList.scrollTop = messageList.scrollHeight;
          }
        } catch (e) {
          if (e.message !== 'Unexpected end of JSON input') console.warn('chunk 解析失败', e.message);
        }
      }
    }

    bubble.parentElement.classList.remove('streaming');
    if (aiResponse) {
      chatHistory.push({ role: 'assistant', content: aiResponse });
      setStatus(true, '已连接');
    } else {
      bubble.textContent = '（模型没有返回内容，请检查 llama-server 日志）';
    }
  } catch (err) {
    bubble.parentElement.classList.remove('streaming');
    bubble.parentElement.classList.add('error');
    bubble.textContent = `出错了：${err.message}`;
    setStatus(false, '模型服务未连接');
    // 失败的一轮不计入上下文，避免污染后续对话
    chatHistory.pop();
  } finally {
    sending = false;
    sendBtn.disabled = false;
    userInput.focus();
  }
}

/* ---------------- 事件绑定 ---------------- */
sendBtn.addEventListener('click', sendMessage);
userInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

tempSlider.addEventListener('input', () => {
  tempValue.textContent = tempSlider.value;
});

document.getElementById('clear-btn').addEventListener('click', () => {
  chatHistory = [];
  messageList.innerHTML = '';
  renderMessage('assistant', '对话已清空，上下文已重置。');
});

document.getElementById('theme-toggle').addEventListener('click', () => {
  document.documentElement.classList.toggle('dark');
});

// 启动即检查一次连接状态，并每 15 秒轮询
checkHealth();
setInterval(checkHealth, 15000);
