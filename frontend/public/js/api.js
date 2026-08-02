// Thin fetch wrapper around the FastAPI backend.
// Tokens are kept in localStorage since this is a real deployed web app
// (not a sandboxed Claude artifact) served by the FastAPI process itself.

const API_BASE = ""; // same origin

const Api = {
  getAccessToken() { return localStorage.getItem("kb_access_token"); },
  getRefreshToken() { return localStorage.getItem("kb_refresh_token"); },
  setTokens(access, refresh) {
    localStorage.setItem("kb_access_token", access);
    localStorage.setItem("kb_refresh_token", refresh);
  },
  clearTokens() {
    localStorage.removeItem("kb_access_token");
    localStorage.removeItem("kb_refresh_token");
  },

  async request(path, { method = "GET", body = null, isForm = false } = {}) {
    const headers = {};
    const token = this.getAccessToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
    if (body && !isForm) headers["Content-Type"] = "application/json";

    let resp = await fetch(API_BASE + path, {
      method,
      headers,
      body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
    });

    // Transparent access-token refresh on 401
    if (resp.status === 401 && this.getRefreshToken() && path !== "/auth/login") {
      const refreshed = await this._tryRefresh();
      if (refreshed) {
        headers["Authorization"] = `Bearer ${this.getAccessToken()}`;
        resp = await fetch(API_BASE + path, {
          method, headers, body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
        });
      }
    }

    if (!resp.ok) {
      let detail;
      try { detail = (await resp.json()).detail; } catch { detail = resp.statusText; }
      throw new Error(detail || `Request failed (${resp.status})`);
    }
    if (resp.status === 204) return null;
    return resp.json();
  },

  async _tryRefresh() {
    try {
      const resp = await fetch(API_BASE + "/auth/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: this.getRefreshToken() }),
      });
      if (!resp.ok) { this.clearTokens(); return false; }
      const data = await resp.json();
      this.setTokens(data.access_token, data.refresh_token);
      return true;
    } catch {
      this.clearTokens();
      return false;
    }
  },

  login(email, password) {
    return this.request("/auth/login", { method: "POST", body: { email, password } });
  },
  me() { return this.request("/auth/me"); },

  sendChatMessage(message, conversationId) {
    return this.request("/chat/message", { method: "POST", body: { message, conversation_id: conversationId || null } });
  },

  listDocuments() { return this.request("/documents"); },
  uploadDocument(formData) { return this.request("/documents/upload", { method: "POST", body: formData, isForm: true }); },
  deleteDocument(id) { return this.request(`/documents/${id}`, { method: "DELETE" }); },

  listReviewQueue(includeReviewed) {
    return this.request(`/feedback/review-queue?include_reviewed=${includeReviewed ? "true" : "false"}`);
  },
  resolveReviewItem(messageId) {
    return this.request(`/feedback/review-queue/${messageId}/resolve`, { method: "POST" });
  },
  submitFeedback(messageId, rating) {
    return this.request("/feedback", { method: "POST", body: { message_id: messageId, rating } });
  },

  listUsers() { return this.request("/users"); },
  updateUser(id, payload) { return this.request(`/users/${id}`, { method: "PATCH", body: payload }); },

  getSummary() { return this.request("/admin/summary"); },
};
