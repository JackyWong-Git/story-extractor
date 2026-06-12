const API = "/api/v1";
const STAGES = [
  { id: "ONBOARDING", label: "破冰" },
  { id: "MATERIAL", label: "素材确认" },
  { id: "EVENT_LINE", label: "事件梳理" },
  { id: "EMOTION_LINE", label: "情绪挖掘" },
  { id: "THOUGHT_LINE", label: "感悟提炼" },
  { id: "OUTLINE", label: "大纲生成" },
  { id: "POLISH", label: "润色打磨" },
  { id: "DONE", label: "完成" },
];

let state = {
  userId: null,
  convId: null,
  currentStage: "ONBOARDING",
  userName: "",
  userDept: "",
  userPos: "",
  sending: false,
};

// ── Init ──────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  buildStageList();
  // Restore from sessionStorage
  const saved = sessionStorage.getItem("story_state");
  if (saved) {
    try {
      const parsed = JSON.parse(saved);
      if (parsed.userId && parsed.convId) {
        state = { ...state, ...parsed };
        document.getElementById("setupForm").style.display = "none";
        document.getElementById("userCard").style.display = "block";
        document.getElementById("userName").textContent = state.userName || "你好";
        document.getElementById("userMeta").textContent = [state.userDept, state.userPos].filter(Boolean).join(" · ") || "信息待补充";
        document.getElementById("welcome").style.display = "none";
        document.getElementById("headerSub").textContent = "正在萃取你的故事";
        document.getElementById("chatInput").disabled = false;
        document.getElementById("sendBtn").disabled = false;
        updateStageUI(state.currentStage);
        loadHistory();
      }
    } catch (e) {}
  }
});

function buildStageList() {
  const list = document.getElementById("stageList");
  STAGES.forEach((s, i) => {
    const div = document.createElement("div");
    div.className = "stage-item";
    div.id = "stage-" + s.id;
    div.innerHTML = `<span class="dot"></span>${i + 1}. ${s.label}`;
    list.appendChild(div);
  });
}

function updateStageUI(stage) {
  state.currentStage = stage;
  let found = false;
  STAGES.forEach((s, i) => {
    const el = document.getElementById("stage-" + s.id);
    if (!el) return;
    el.className = "stage-item";
    if (s.id === stage) { el.classList.add("active"); found = true; }
    else if (!found) el.classList.add("done");
  });
  document.getElementById("headerSub").textContent = `当前阶段 · ${STAGES.find(s=>s.id===stage)?.label || stage}`;
  saveState();
}

// ── Start Session ────────────────────────────
async function startSession() {
  const name = document.getElementById("nameInput").value.trim();
  const dept = document.getElementById("deptInput").value.trim();
  const pos = document.getElementById("posInput").value.trim();
  if (!name) { toast("请填写姓名", "error"); return; }

  try {
    // Create user
    const uResp = await fetch(`${API}/users`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, department: dept, position: pos }),
    });
    if (!uResp.ok) { const e = await uResp.json(); throw new Error(e.detail); }
    const user = await uResp.json();

    // Create conversation
    const cResp = await fetch(`${API}/conversations`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: user.id }),
    });
    if (!cResp.ok) { const e = await cResp.json(); throw new Error(e.detail); }
    const conv = await cResp.json();

    state.userId = user.id;
    state.convId = conv.id;
    state.userName = name;
    state.userDept = dept;
    state.userPos = pos;
    state.currentStage = conv.current_stage || "ONBOARDING";

    document.getElementById("setupForm").style.display = "none";
    document.getElementById("userCard").style.display = "block";
    document.getElementById("userName").textContent = name;
    document.getElementById("userMeta").textContent = [dept, pos].filter(Boolean).join(" · ") || "信息待补充";
    document.getElementById("welcome").style.display = "none";
    document.getElementById("chatInput").disabled = false;
    document.getElementById("sendBtn").disabled = false;
    document.getElementById("headerSub").textContent = "破冰中...";

    saveState();
    updateStageUI(state.currentStage);

    // Show greeting
    addBubble("你好！👋 我是你的故事萃取助手，我会像朋友聊天一样，帮你把一段工作经历变成一个精彩的故事。先认识一下你吧，怎么称呼？", "assistant");
    toast("准备就绪", "success");
  } catch (err) {
    toast(err.message, "error");
  }
}

// ── Chat ─────────────────────────────────────
async function sendMessage() {
  if (state.sending) return;
  const input = document.getElementById("chatInput");
  const msg = input.value.trim();
  if (!msg || !state.convId) return;

  addBubble(msg, "user");
  input.value = "";
  state.sending = true;
  document.getElementById("sendBtn").disabled = true;

  const typingEl = addTyping();
  scrollBottom();

  try {
    const resp = await fetch(`${API}/conversations/${state.convId}/messages`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content: msg }),
    });

    if (!resp.ok) { const e = await resp.json(); throw new Error(e.detail); }
    const data = await resp.json();

    // Remove typing indicator
    typingEl?.remove();

    addBubble(data.content, "assistant");

    // Fetch updated stage
    const cResp = await fetch(`${API}/conversations/${state.convId}`);
    const conv = await cResp.json();
    updateStageUI(conv.current_stage || state.currentStage);

    scrollBottom();
  } catch (err) {
    typingEl?.remove();
    toast(err.message || "发送失败", "error");
  } finally {
    state.sending = false;
    document.getElementById("sendBtn").disabled = false;
  }
}

async function loadHistory() {
  if (!state.convId) return;
  try {
    const resp = await fetch(`${API}/conversations/${state.convId}`);
    if (!resp.ok) return;
    const conv = await resp.json();
    const msgs = conv.messages || [];
    if (msgs.length === 0) return;

    document.getElementById("chatMessages").innerHTML = "";
    msgs.forEach(m => addBubble(m.content, m.role));
    updateStageUI(conv.current_stage || state.currentStage);
    scrollBottom();
  } catch (e) {}
}

// ── UI Helpers ───────────────────────────────
function addBubble(text, role) {
  const container = document.getElementById("chatMessages");
  const div = document.createElement("div");
  div.className = `message ${role}`;
  div.innerHTML = `
    <div class="avatar-msg">${role === "user" ? "👤" : "✨"}</div>
    <div class="bubble">${formatContent(text)}</div>
  `;
  container.appendChild(div);
  scrollBottom();
}

function addTyping() {
  const container = document.getElementById("chatMessages");
  const div = document.createElement("div");
  div.className = "message assistant";
  div.id = "typing-" + Date.now();
  div.innerHTML = `
    <div class="avatar-msg">✨</div>
    <div class="bubble"><div class="typing-indicator"><span></span><span></span><span></span></div></div>
  `;
  container.appendChild(div);
  scrollBottom();
  return div;
}

function scrollBottom() {
  const el = document.getElementById("chatMessages");
  setTimeout(() => { el.scrollTop = el.scrollHeight; }, 50);
}

function formatContent(text) {
  if (!text) return "";
  // Very basic: wrap paragraphs in <p>, convert urls
  return text
    .split("\n\n").filter(Boolean).map(p =>
      `<p>${p.replace(/\n/g, "<br>")}</p>`
    ).join("");
}

function toast(message, type = "") {
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 2500);
}

function saveState() {
  sessionStorage.setItem("story_state", JSON.stringify({
    userId: state.userId,
    convId: state.convId,
    currentStage: state.currentStage,
    userName: state.userName,
    userDept: state.userDept,
    userPos: state.userPos,
  }));
}
