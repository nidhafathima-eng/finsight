/* FinSight - FinBot Chatbot Widget v4 */

(function () {
  const API_BASE = "http://127.0.0.1:5000/api";

  const QUICK_CHIPS = [
    "💰 My balance", "📊 Spending analysis", "💡 Save more",
    "🎯 My goals", "📅 This month", "💳 My EMIs",
    "🔔 Any alerts?", "📈 Investment tips"
  ];

  function buildChatbot() {
    // Prevent duplicate chatbot
    if (document.getElementById("chatbot-toggle")) return;

    const wrapper = document.createElement("div");
    wrapper.innerHTML = `
      <button class="chatbot-btn" id="chatbot-toggle" title="Chat with FinBot">
        🤖
        <div class="chatbot-badge" id="chat-badge" style="display:flex">1</div>
      </button>

      <div class="chatbot-window" id="chatbot-window">
        <div class="chat-header">
          <div class="bot-avatar">🤖</div>
          <div class="bot-info">
            <h4>FinBot</h4>
            <span id="bot-status">🟢 Online — Your Finance Advisor</span>
          </div>
          <button class="chat-close" id="chat-close">✕</button>
        </div>

        <div class="chat-chips" id="chat-chips">
          ${QUICK_CHIPS.map(c => `<div class="chip" onclick="chatSendChip('${c}')">${c}</div>`).join("")}
        </div>

        <div class="chat-messages" id="chat-messages"></div>

        <div class="chat-input-area">
          <input type="text" class="chat-input" id="chat-input"
                 placeholder="Ask me anything about your finances..."
                 onkeydown="if(event.key==='Enter') chatSendMessage()"/>
          <button class="chat-send" onclick="chatSendMessage()">➤</button>
        </div>
      </div>
    `;
    document.body.appendChild(wrapper);

    document.getElementById("chatbot-toggle").addEventListener("click", toggleChat);
    document.getElementById("chat-close").addEventListener("click", closeChat);

    // Show welcome message
    addBotMessage("👋 Hi! I'm **FinBot** — your AI finance advisor!\n\nAsk me about your spending, EMIs, goals, budget, savings, or investments. Type **hi** to see all options! 😊");
  }

  function toggleChat() {
    const win   = document.getElementById("chatbot-window");
    const badge = document.getElementById("chat-badge");
    win.classList.toggle("open");
    if (win.classList.contains("open")) {
      if (badge) badge.style.display = "none";
      const input = document.getElementById("chat-input");
      if (input) input.focus();
    }
  }

  function closeChat() {
    const win = document.getElementById("chatbot-window");
    if (win) win.classList.remove("open");
  }

  function formatText(text) {
    // Convert **bold** to <strong>
    return text.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  }

  function addBotMessage(text) {
    const messages = document.getElementById("chat-messages");
    if (!messages) return;
    const now = new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
    const div = document.createElement("div");
    div.className = "msg bot";
    div.innerHTML = `
      <div class="msg-avatar">🤖</div>
      <div>
        <div class="msg-bubble">${formatText(text)}</div>
        <div class="msg-time">${now}</div>
      </div>`;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  function addUserMessage(text) {
    const messages = document.getElementById("chat-messages");
    if (!messages) return;
    const now = new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
    const div = document.createElement("div");
    div.className = "msg user";
    div.innerHTML = `
      <div class="msg-avatar">👤</div>
      <div>
        <div class="msg-bubble">${text}</div>
        <div class="msg-time">${now}</div>
      </div>`;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  function showTyping() {
    const messages = document.getElementById("chat-messages");
    if (!messages) return;
    const div = document.createElement("div");
    div.className = "msg bot";
    div.id = "typing-indicator";
    div.innerHTML = `
      <div class="msg-avatar">🤖</div>
      <div class="msg-bubble" style="padding:8px 14px">
        <div class="typing-dots"><span></span><span></span><span></span></div>
      </div>`;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  function hideTyping() {
    const el = document.getElementById("typing-indicator");
    if (el) el.remove();
  }

  window.chatSendChip = function(text) {
    const clean = text.replace(/^[^\s]+\s/, "");
    const input = document.getElementById("chat-input");
    if (input) input.value = clean;
    chatSendMessage();
  };

  window.chatSendMessage = async function() {
    const input   = document.getElementById("chat-input");
    if (!input) return;
    const message = input.value.trim();
    if (!message) return;

    addUserMessage(message);
    input.value = "";
    showTyping();

    const token = localStorage.getItem("fs_token");
    if (!token) {
      hideTyping();
      addBotMessage("❌ Please login first to use FinBot!");
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/chatbot/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({ message })
      });

      hideTyping();

      if (res.ok) {
        const data = await res.json();
        addBotMessage(data.response);
      } else {
        const err = await res.json().catch(() => ({}));
        addBotMessage("❌ " + (err.error || "Sorry, something went wrong. Try again!"));
      }
    } catch (err) {
      hideTyping();
      addBotMessage("❌ Cannot reach server. Make sure the backend is running:\n**python app.py** in the server folder!");
    }
  };

  // Load CSS
  const link = document.createElement("link");
  link.rel  = "stylesheet";
  link.href = "../css/chatbot.css";
  document.head.appendChild(link);

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", buildChatbot);
  } else {
    buildChatbot();
  }
})();