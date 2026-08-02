// App state
let currentUser = null;
let currentConversationId = null;
const PRIVILEGED_ROLES = ["admin", "manager"];

const TABS = [
  { id: "chat", label: "Chat", roles: null },              // everyone
  { id: "documents", label: "Documents", roles: PRIVILEGED_ROLES },
  { id: "review", label: "Review Queue", roles: PRIVILEGED_ROLES },
  { id: "users", label: "Users", roles: PRIVILEGED_ROLES },
  { id: "dashboard", label: "Overview", roles: PRIVILEGED_ROLES },
];

function $(sel) { return document.querySelector(sel); }
function el(tag, opts = {}, children = []) {
  const e = document.createElement(tag);
  Object.entries(opts).forEach(([k, v]) => {
    if (k === "class") e.className = v;
    else if (k === "html") e.innerHTML = v;
    else e.setAttribute(k, v);
  });
  children.forEach(c => e.appendChild(c));
  return e;
}

// ---------- Boot ----------
document.addEventListener("DOMContentLoaded", async () => {
  $("#login-form").addEventListener("submit", onLogin);
  $("#logout-btn").addEventListener("click", onLogout);
  $("#chat-form").addEventListener("submit", onSendChat);
  $("#upload-form").addEventListener("submit", onUploadDocument);
  $("#refresh-docs-btn").addEventListener("click", loadDocuments);
  $("#refresh-queue-btn").addEventListener("click", loadReviewQueue);
  $("#include-reviewed-check").addEventListener("change", loadReviewQueue);
  $("#refresh-users-btn").addEventListener("click", loadUsers);
  $("#refresh-summary-btn").addEventListener("click", loadSummary);

  if (Api.getAccessToken()) {
    try {
      currentUser = await Api.me();
      showApp();
    } catch {
      Api.clearTokens();
      showLogin();
    }
  } else {
    showLogin();
  }
});

function showLogin() {
  $("#login-view").classList.remove("hidden");
  $("#app-view").classList.add("hidden");
}

function showApp() {
  $("#login-view").classList.add("hidden");
  $("#app-view").classList.remove("hidden");
  $("#current-user-label").textContent = `${currentUser.name} (${currentUser.role.name})`;
  buildNav();
  switchTab("chat");
}

async function onLogin(e) {
  e.preventDefault();
  $("#login-error").textContent = "";
  const email = $("#login-email").value.trim();
  const password = $("#login-password").value;
  try {
    const tokens = await Api.login(email, password);
    Api.setTokens(tokens.access_token, tokens.refresh_token);
    currentUser = await Api.me();
    showApp();
  } catch (err) {
    $("#login-error").textContent = err.message;
  }
}

function onLogout() {
  Api.clearTokens();
  currentUser = null;
  currentConversationId = null;
  $("#chat-window").innerHTML = "";
  showLogin();
}

// ---------- Nav / tabs ----------
function buildNav() {
  const nav = $("#main-nav");
  nav.innerHTML = "";
  const isPrivileged = PRIVILEGED_ROLES.includes(currentUser.role.name);
  TABS.forEach(tab => {
    if (tab.roles && !isPrivileged) return;
    const btn = el("button", {}, []);
    btn.textContent = tab.label;
    btn.addEventListener("click", () => switchTab(tab.id));
    btn.dataset.tabId = tab.id;
    nav.appendChild(btn);
  });
}

function switchTab(tabId) {
  document.querySelectorAll(".tab").forEach(t => t.classList.add("hidden"));
  document.querySelectorAll("#main-nav button").forEach(b => b.classList.toggle("active", b.dataset.tabId === tabId));
  $(`#tab-${tabId}`).classList.remove("hidden");

  if (tabId === "documents") loadDocuments();
  if (tabId === "review") loadReviewQueue();
  if (tabId === "users") loadUsers();
  if (tabId === "dashboard") loadSummary();
}

// ---------- Chat ----------
async function onSendChat(e) {
  e.preventDefault();
  const input = $("#chat-input");
  const message = input.value.trim();
  if (!message) return;
  input.value = "";

  appendChatMessage({ sender: "user", content: message });
  const thinkingEl = appendChatMessage({ sender: "bot", content: "Thinking…", pending: true });

  try {
    const resp = await Api.sendChatMessage(message, currentConversationId);
    currentConversationId = resp.conversation_id;
    thinkingEl.remove();
    appendChatMessage({
      sender: "bot",
      content: resp.answer,
      confidence: resp.confidence_score,
      refused: resp.refused,
      needsReview: resp.needs_review,
      citations: resp.citations,
      messageId: resp.message_id,
    });
  } catch (err) {
    thinkingEl.remove();
    appendChatMessage({ sender: "bot", content: `Error: ${err.message}`, refused: true });
  }
}

function appendChatMessage({ sender, content, confidence, refused, needsReview, citations, messageId, pending }) {
  const wrap = el("div", { class: `msg msg-${sender}${refused ? " refused" : ""}` });
  const bubble = el("div", { class: "msg-bubble" });
  bubble.textContent = content;
  wrap.appendChild(bubble);

  if (sender === "bot" && !pending) {
    const meta = el("div", { class: "msg-meta" });
    if (typeof confidence === "number") {
      const span = el("span", { class: confidence < 0.55 ? "low" : "" });
      span.textContent = `Confidence: ${(confidence * 100).toFixed(0)}%`;
      meta.appendChild(span);
    }
    if (needsReview) meta.appendChild(document.createTextNode("  · Flagged for review"));
    wrap.appendChild(meta);

    if (citations && citations.length) {
      const citeRow = el("div", { class: "msg-meta" });
      citations.forEach((c, i) => {
        const tag = el("span", { class: "citation-tag" });
        tag.textContent = `Source ${i + 1} (${(c.relevance_score * 100).toFixed(0)}%)`;
        citeRow.appendChild(tag);
      });
      wrap.appendChild(citeRow);
    }

    if (messageId) {
      const fbRow = el("div", { class: "feedback-row" });
      ["helpful", "incorrect", "incomplete"].forEach(rating => {
        const b = el("button", {});
        b.textContent = rating;
        b.addEventListener("click", async () => {
          try {
            await Api.submitFeedback(messageId, rating);
            fbRow.querySelectorAll("button").forEach(x => x.classList.remove("selected"));
            b.classList.add("selected");
          } catch (err) { alert(err.message); }
        });
        fbRow.appendChild(b);
      });
      wrap.appendChild(fbRow);
    }
  }

  $("#chat-window").appendChild(wrap);
  $("#chat-window").scrollTop = $("#chat-window").scrollHeight;
  return wrap;
}

// ---------- Documents ----------
async function onUploadDocument(e) {
  e.preventDefault();
  $("#upload-success").textContent = "";
  const formData = new FormData();
  formData.append("title", $("#doc-title").value);
  formData.append("source_type", $("#doc-source-type").value);
  formData.append("access_role", $("#doc-access-role").value);
  formData.append("file", $("#doc-file").files[0]);

  try {
    await Api.uploadDocument(formData);
    $("#upload-success").textContent = "Uploaded — processing in the background.";
    $("#upload-form").reset();
    setTimeout(loadDocuments, 1500);
  } catch (err) {
    alert(err.message);
  }
}

async function loadDocuments() {
  const tbody = $("#documents-table-body");
  tbody.innerHTML = "<tr><td colspan='7'>Loading…</td></tr>";
  try {
    const docs = await Api.listDocuments();
    tbody.innerHTML = "";
    docs.forEach(doc => {
      const tr = el("tr", {}, [
        el("td", { html: doc.title }),
        el("td", { html: doc.source_type }),
        el("td", { html: doc.access_role }),
        el("td", { html: `<span class="badge badge-${doc.status}">${doc.status}</span>` }),
        el("td", { html: String(doc.version) }),
        el("td", { html: new Date(doc.created_at).toLocaleString() }),
      ]);
      const actionsTd = el("td", {});
      const delBtn = el("button", { class: "table-btn" });
      delBtn.textContent = "Delete";
      delBtn.addEventListener("click", async () => {
        if (!confirm(`Delete "${doc.title}"?`)) return;
        await Api.deleteDocument(doc.id);
        loadDocuments();
      });
      actionsTd.appendChild(delBtn);
      tr.appendChild(actionsTd);
      tbody.appendChild(tr);
    });
    if (!docs.length) tbody.innerHTML = "<tr><td colspan='7'>No documents yet.</td></tr>";
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan='7'>Error: ${err.message}</td></tr>`;
  }
}

// ---------- Review queue ----------
async function loadReviewQueue() {
  const tbody = $("#review-queue-table-body");
  tbody.innerHTML = "<tr><td colspan='5'>Loading…</td></tr>";
  try {
    const includeReviewed = $("#include-reviewed-check").checked;
    const items = await Api.listReviewQueue(includeReviewed);
    tbody.innerHTML = "";
    items.forEach(item => {
      const tr = el("tr", {}, [
        el("td", { html: item.content.length > 140 ? item.content.slice(0, 140) + "…" : item.content }),
        el("td", { html: item.confidence_score != null ? `${(item.confidence_score * 100).toFixed(0)}%` : "—" }),
        el("td", { html: String(item.negative_feedback_count) }),
        el("td", { html: `<span class="badge badge-${item.reviewed ? "active" : "processing"}">${item.reviewed ? "resolved" : "open"}</span>` }),
      ]);
      const actionsTd = el("td", {});
      if (!item.reviewed) {
        const btn = el("button", { class: "table-btn" });
        btn.textContent = "Mark resolved";
        btn.addEventListener("click", async () => {
          await Api.resolveReviewItem(item.message_id);
          loadReviewQueue();
        });
        actionsTd.appendChild(btn);
      }
      tr.appendChild(actionsTd);
      tbody.appendChild(tr);
    });
    if (!items.length) tbody.innerHTML = "<tr><td colspan='5'>Nothing to review right now.</td></tr>";
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan='5'>Error: ${err.message}</td></tr>`;
  }
}

// ---------- Users ----------
async function loadUsers() {
  const tbody = $("#users-table-body");
  tbody.innerHTML = "<tr><td colspan='6'>Loading…</td></tr>";
  try {
    const usersList = await Api.listUsers();
    tbody.innerHTML = "";
    usersList.forEach(u => {
      const tr = el("tr", {}, [
        el("td", { html: u.name }),
        el("td", { html: u.email }),
        el("td", { html: u.role.name }),
        el("td", { html: u.department || "—" }),
        el("td", { html: `<span class="badge badge-${u.is_active ? "active" : "inactive"}">${u.is_active ? "active" : "disabled"}</span>` }),
      ]);
      const actionsTd = el("td", {});
      if (currentUser.role.name === "admin" && u.id !== currentUser.id) {
        const btn = el("button", { class: "table-btn" });
        btn.textContent = u.is_active ? "Disable" : "Enable";
        btn.addEventListener("click", async () => {
          await Api.updateUser(u.id, { is_active: !u.is_active });
          loadUsers();
        });
        actionsTd.appendChild(btn);
      }
      tr.appendChild(actionsTd);
      tbody.appendChild(tr);
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan='6'>Error: ${err.message}</td></tr>`;
  }
}

// ---------- Dashboard summary ----------
async function loadSummary() {
  const container = $("#summary-stats");
  container.innerHTML = "Loading…";
  try {
    const s = await Api.getSummary();
    const cards = [
      ["Users", s.total_users],
      ["Documents", s.total_documents],
      ["Ready", s.documents_ready],
      ["Processing", s.documents_processing],
      ["Failed", s.documents_failed],
      ["Conversations", s.total_conversations],
      ["Messages", s.total_messages],
      ["Needs Review", s.messages_needing_review],
      ["Feedback Entries", s.total_feedback],
    ];
    container.innerHTML = "";
    cards.forEach(([label, value]) => {
      container.appendChild(el("div", { class: "stat-card" }, [
        el("div", { class: "stat-value", html: String(value) }),
        el("div", { class: "stat-label", html: label }),
      ]));
    });
  } catch (err) {
    container.innerHTML = `Error: ${err.message}`;
  }
}
