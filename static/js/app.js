const BASE_URL = "/api/v1";
let currentUserId = null;
let currentConvId = null;

function showStatus(elementId, message, type = "info") {
    const el = document.getElementById(elementId);
    el.textContent = message;
    el.className = `status ${type}`;
}

async function createUser() {
    const name = document.getElementById("userName").value;
    const dept = document.getElementById("userDept").value;
    const pos = document.getElementById("userPos").value;

    showStatus("userStatus", "创建中...", "info");

    try {
        const resp = await fetch(`${BASE_URL}/users`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, department: dept, position: pos }),
        });

        const data = await resp.json();
        if (resp.ok) {
            currentUserId = data.id;
            document.getElementById("userId").textContent = data.id;
            document.getElementById("userInfo").style.display = "block";
            showStatus("userStatus", "✓ 用户创建成功", "success");

            setTimeout(() => {
                document.getElementById("convSection").style.display = "block";
            }, 500);
        } else {
            showStatus("userStatus", `✗ 错误: ${data.detail || "未知错误"}`, "error");
        }
    } catch (err) {
        showStatus("userStatus", `✗ 网络错误: ${err.message}`, "error");
    }
}

async function createConversation() {
    if (!currentUserId) {
        showStatus("convStatus", "✗ 请先创建用户", "error");
        return;
    }

    const storyType = document.getElementById("storyType").value || null;
    showStatus("convStatus", "创建中...", "info");

    try {
        const resp = await fetch(`${BASE_URL}/conversations`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                user_id: currentUserId,
                story_type: storyType,
            }),
        });

        const data = await resp.json();
        if (resp.ok) {
            currentConvId = data.id;
            document.getElementById("convId").textContent = data.id;
            document.getElementById("currentStage").textContent = data.current_stage;
            document.getElementById("convInfo").style.display = "block";
            showStatus("convStatus", "✓ 对话创建成功", "success");

            setTimeout(() => {
                document.getElementById("chatSection").style.display = "block";
                document.getElementById("storiesSection").style.display = "block";
                loadInitialPrompt();
            }, 500);
        } else {
            showStatus("convStatus", `✗ 错误: ${data.detail || "未知错误"}`, "error");
        }
    } catch (err) {
        showStatus("convStatus", `✗ 网络错误: ${err.message}`, "error");
    }
}

async function loadInitialPrompt() {
    // Load initial stage message from conversation
    try {
        const resp = await fetch(`${BASE_URL}/conversations/${currentConvId}`);
        const conv = await resp.json();

        const chatMessages = document.getElementById("chatMessages");
        chatMessages.innerHTML = "";

        // Add initial bot greeting based on stage
        const greeting = `你好！👋 欢迎来到故事生成 Agent。\n我是您的故事顾问，让我们一起从您的经历中挖掘精彩的故事。\n请先告诉我您的称呼、所在部门和职位，这样我更好地理解您的背景。`;
        addMessage(greeting, "assistant");
    } catch (err) {
        console.error("Failed to load conversation:", err);
    }
}

function addMessage(content, role) {
    const chatMessages = document.getElementById("chatMessages");
    const messageDiv = document.createElement("div");
    messageDiv.className = `chat-message ${role}`;

    const bubble = document.createElement("div");
    bubble.className = "chat-bubble";
    bubble.textContent = content;

    messageDiv.appendChild(bubble);
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function sendMessage() {
    const input = document.getElementById("chatInput");
    const message = input.value.trim();

    if (!message) return;
    if (!currentConvId) {
        showStatus("chatStatus", "✗ 请先创建对话", "error");
        return;
    }

    addMessage(message, "user");
    input.value = "";
    showStatus("chatStatus", "等待回复...", "info");

    try {
        const resp = await fetch(`${BASE_URL}/conversations/${currentConvId}/messages`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ content: message }),
        });

        const data = await resp.json();
        if (resp.ok) {
            addMessage(data.content, "assistant");
            showStatus("chatStatus", "", "info");

            // Update stage info
            const convResp = await fetch(`${BASE_URL}/conversations/${currentConvId}`);
            const conv = await convResp.json();
            document.getElementById("currentStage").textContent = conv.current_stage;
        } else {
            showStatus("chatStatus", `✗ 错误: ${data.detail || "未知错误"}`, "error");
        }
    } catch (err) {
        showStatus("chatStatus", `✗ 网络错误: ${err.message}`, "error");
    }
}

function handleKeyPress(event) {
    if (event.key === "Enter") {
        sendMessage();
    }
}

async function loadStories() {
    if (!currentUserId) {
        showStatus("storiesSection", "✗ 请先创建用户", "error");
        return;
    }

    try {
        const resp = await fetch(`${BASE_URL}/stories?user_id=${currentUserId}`);
        const stories = await resp.json();

        const storiesList = document.getElementById("storiesList");
        storiesList.innerHTML = "";

        if (!Array.isArray(stories) || stories.length === 0) {
            storiesList.innerHTML = "<p style='text-align:center;color:#9ca3af;'>还没有生成故事。继续聊天来完成故事萃取吧！</p>";
            return;
        }

        stories.forEach((story) => {
            const card = document.createElement("div");
            card.className = "story-card";
            const typeLabel = story.story_type === "single" ? "单事件" : story.story_type === "multi" ? "多事件" : story.story_type;
            const statusLabel = story.status === "draft" ? "草稿" : story.status === "published" ? "已发布" : story.status;
            card.innerHTML = `
                <h3>${story.title || "未命名故事"}</h3>
                <p><strong>故事类型:</strong> ${typeLabel}</p>
                <p><strong>状态:</strong> ${statusLabel}</p>
                <p><strong>更新时间:</strong> ${new Date(story.updated_at).toLocaleString()}</p>
            `;
            card.style.cursor = "pointer";
            card.addEventListener("click", () => loadStoryDetail(story.id));
            storiesList.appendChild(card);
        });
    } catch (err) {
        console.error("Failed to load stories:", err);
    }
}

async function loadStoryDetail(storyId) {
    try {
        const resp = await fetch(`${BASE_URL}/stories/${storyId}`);
        if (!resp.ok) throw new Error("Story not found");
        const story = await resp.json();

        const modal = document.createElement("div");
        modal.className = "story-modal";
        modal.innerHTML = `
            <div class="story-modal-content">
                <span class="story-modal-close" onclick="this.parentElement.parentElement.remove()">&times;</span>
                <h2>${story.title || "未命名故事"}</h2>
                <p><strong>核心主旨:</strong> ${story.core_theme || "未设定"}</p>
                <p><strong>故事类型:</strong> ${story.story_type === "single" ? "单事件" : story.story_type === "multi" ? "多事件" : story.story_type}</p>
                <p><strong>状态:</strong> ${story.status === "draft" ? "草稿" : story.status === "published" ? "已发布" : story.status}</p>
                ${story.full_text ? `<div class="story-full-text">${story.full_text}</div>` : "<p style='color:#9ca3af;'>故事内容尚未生成</p>"}
            </div>
        `;
        document.body.appendChild(modal);
        modal.addEventListener("click", (e) => {
            if (e.target === modal) modal.remove();
        });
    } catch (err) {
        console.error("Failed to load story detail:", err);
    }
}

// Initialize on page load
document.addEventListener("DOMContentLoaded", () => {
    // Load user from localStorage if exists
    const savedUserId = localStorage.getItem("currentUserId");
    if (savedUserId) {
        currentUserId = savedUserId;
        document.getElementById("userId").textContent = savedUserId;
        document.getElementById("userInfo").style.display = "block";
        document.getElementById("convSection").style.display = "block";
    }
});

// Save user ID to localStorage
document.addEventListener("change", () => {
    if (currentUserId) {
        localStorage.setItem("currentUserId", currentUserId);
    }
});
