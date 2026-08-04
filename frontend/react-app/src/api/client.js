// ─── Token helpers ───────────────────────────────────────────────────────────
const getToken  = () => localStorage.getItem('kb_access_token');
const getRefresh = () => localStorage.getItem('kb_refresh_token');
const setTokens  = (access, refresh) => {
  localStorage.setItem('kb_access_token', access);
  localStorage.setItem('kb_refresh_token', refresh);
};
export const clearTokens = () => {
  localStorage.removeItem('kb_access_token');
  localStorage.removeItem('kb_refresh_token');
};

// ─── Core fetch wrapper ──────────────────────────────────────────────────────
async function _tryRefresh() {
  try {
    const r = await fetch('/auth/refresh', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: getRefresh() }),
    });
    if (!r.ok) { clearTokens(); return false; }
    const d = await r.json();
    setTokens(d.access_token, d.refresh_token);
    return true;
  } catch {
    clearTokens();
    return false;
  }
}

export async function request(path, { method = 'GET', body = null, isForm = false } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (body && !isForm) headers['Content-Type'] = 'application/json';

  const opts = { method, headers, body: body ? (isForm ? body : JSON.stringify(body)) : undefined };
  let resp = await fetch(path, opts);

  if (resp.status === 401 && getRefresh() && path !== '/auth/login') {
    const refreshed = await _tryRefresh();
    if (refreshed) {
      headers['Authorization'] = `Bearer ${getToken()}`;
      resp = await fetch(path, { ...opts, headers });
    }
  }

  if (!resp.ok) {
    let detail;
    try { detail = (await resp.json()).detail; } catch { detail = resp.statusText; }
    throw new Error(detail || `Request failed (${resp.status})`);
  }
  if (resp.status === 204) return null;
  return resp.json();
}

export { setTokens, getToken };
