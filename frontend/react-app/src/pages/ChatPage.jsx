import { useState, useEffect, useRef, useCallback } from 'react';
import { Plus, Trash2, Paperclip, Send, Bot, User, AlertTriangle, X } from 'lucide-react';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';

// ── Time grouping helper ─────────────────────────────────────────────────────
function timeLabel(dateStr) {
  const d = new Date(dateStr);
  const diff = Math.floor((Date.now() - d) / 86400000);
  if (diff === 0) return 'Today';
  if (diff === 1) return 'Yesterday';
  if (diff < 7)  return `${diff} days ago`;
  return d.toLocaleDateString();
}

// ── Confirm modal ────────────────────────────────────────────────────────────
function ConfirmModal({ message, onOk, onCancel }) {
  const [processing, setProcessing] = useState(false);

  const handleOk = async () => {
    setProcessing(true);
    try { await onOk(); } catch (e) { /* ignore or handle */ }
    setProcessing(false);
  };

  return (
    <div className="modal-overlay">
      <div className="modal-card">
        <div className="modal-header">
          <AlertTriangle size={20} className="modal-icon warning" />
          <h3>Confirm action</h3>
        </div>
        <p>{message}</p>
        <div className="modal-buttons">
          <button className="btn-ghost" onClick={onCancel} disabled={processing}>Cancel</button>
          <button className="danger-btn" onClick={handleOk} disabled={processing}>
            {processing ? 'Processing...' : 'Delete'}
          </button>
        </div>
      </div>
    </div>
  );
}

// ── Main ChatPage ────────────────────────────────────────────────────────────
export default function ChatPage() {
  const { user } = useAuth();
  const canAttach = ['admin', 'manager'].includes(user?.role?.name);

  const [conversations,  setConversations]  = useState([]);
  const [activeConvId,   setActiveConvId]   = useState(null);
  const [messages,       setMessages]       = useState([]);
  const [input,          setInput]          = useState('');
  const [sending,        setSending]        = useState(false);
  const [attachedDocs,   setAttachedDocs]   = useState([]);
  const [uploading,      setUploading]      = useState(false);
  const [confirm,        setConfirm]        = useState(null);
  const [documents,      setDocuments]      = useState([]);
  const messagesEndRef = useRef(null);
  const fileInputRef   = useRef(null);

  // ── Load sidebar ──────────────────────────────────────────────────────────
  const loadSidebar = useCallback(async () => {
    try { 
      setConversations(await api.listConversations()); 
      if (canAttach) setDocuments(await api.listDocuments());
    } catch {}
  }, [canAttach]);

  useEffect(() => { loadSidebar(); }, [loadSidebar]);
  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  // ── Open conversation ─────────────────────────────────────────────────────
  const openConv = async (id) => {
    setActiveConvId(id);
    setMessages([]);
    try {
      const msgs = await api.getMessages(id);
      setMessages(msgs.map(m => ({ sender: m.sender, content: m.content, confidence: m.confidence_score })));
    } catch {}
  };

  // ── New chat ──────────────────────────────────────────────────────────────
  const newChat = () => {
    setActiveConvId(null);
    setMessages([]);
    setAttachedDocs([]);
  };

  // ── Delete conversation ───────────────────────────────────────────────────
  const deleteConv = (id) => {
    setConfirm({
      message: 'Delete this conversation? All messages will be lost.',
      onOk: async () => {
        await api.deleteConversation(id);
        if (activeConvId === id) newChat();
        await loadSidebar();
        setConfirm(null);
      },
    });
  };

  // ── File attach ───────────────────────────────────────────────────────────
  const onFileChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    e.target.value = '';
    setUploading(true);
    try {
      const ext = file.name.split('.').pop().toLowerCase();
      const typeMap = { pdf: 'pdf', txt: 'text', md: 'text', docx: 'docx' };
      const fd = new FormData();
      fd.append('title', file.name);
      fd.append('source_type', typeMap[ext] || 'text');
      fd.append('access_role', 'customer');
      fd.append('file', file);
      const doc = await api.uploadDocument(fd);
      setAttachedDocs(prev => [...prev, { id: doc.id, name: file.name }]);
    } catch (err) { alert(`Upload failed: ${err.message}`); }
    finally { setUploading(false); }
  };

  // ── Send message ──────────────────────────────────────────────────────────
  const sendMessage = async (e) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || sending) return;
    setInput('');
    const isNew = !activeConvId;

    setMessages(ms => [...ms, { sender: 'user', content: text }, { sender: 'bot', content: '…', pending: true }]);
    setSending(true);

    try {
      const body = {
        message: text,
        conversation_id: activeConvId || null,
        ...(attachedDocs.length > 0 ? { document_ids: attachedDocs.map(d => d.id) } : {}),
      };
      const resp = await api.sendMessage(body);
      setActiveConvId(resp.conversation_id);
      setMessages(ms => [
        ...ms.filter(m => !m.pending),
        { sender: 'bot', content: resp.answer, confidence: resp.confidence_score, refused: resp.refused, citations: resp.citations },
      ]);
      if (isNew) loadSidebar();
    } catch (err) {
      setMessages(ms => [
        ...ms.filter(m => !m.pending),
        { sender: 'bot', content: `Error: ${err.message}`, refused: true },
      ]);
    } finally { setSending(false); }
  };

  // ── Group conversations ───────────────────────────────────────────────────
  const groups = conversations.reduce((acc, c) => {
    const lbl = timeLabel(c.created_at);
    (acc[lbl] = acc[lbl] || []).push(c);
    return acc;
  }, {});

  return (
    <div className="chat-container">
      {confirm && <ConfirmModal {...confirm} onCancel={() => setConfirm(null)} />}

      {/* ── Sidebar ── */}
      <div className="chat-sidebar">
        <button className="new-chat-btn" onClick={newChat}>
          <Plus size={16} /><span>New Chat</span>
        </button>
        <div className="conv-list">
          {conversations.length === 0 && (
            <p className="conv-empty">No conversations yet.<br />Start chatting below.</p>
          )}
          {Object.entries(groups).map(([label, items]) => (
            <div key={label}>
              <div className="conv-group-label">{label}</div>
              {items.map(c => (
                <div
                  key={c.id}
                  className={`conv-item${c.id === activeConvId ? ' active' : ''}`}
                  onClick={() => openConv(c.id)}
                >
                  <div className="conv-item-text">
                    <div className="conv-item-title">{c.preview || 'New Conversation'}</div>
                    <div className="conv-item-meta">{new Date(c.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</div>
                  </div>
                  <button className="conv-delete-btn" title="Delete" onClick={ev => { ev.stopPropagation(); deleteConv(c.id); }}>
                    <Trash2 size={13} />
                  </button>
                </div>
              ))}
            </div>
          ))}
        </div>
      </div>

      {/* ── Main ── */}
      <div className="chat-main">
        <div className="chat-window">
          {messages.length === 0 && (
            <div className="chat-empty">
              <Bot size={40} className="chat-empty-icon" />
              <p>Ask anything — I'll ground my answer in the knowledge base.</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`msg msg-${m.sender}${m.refused ? ' refused' : ''}`}>
              <div className="msg-avatar">
                {m.sender === 'user' ? <User size={14} /> : <Bot size={14} />}
              </div>
              <div className="msg-body">
                <div className={`msg-bubble${m.pending ? ' pending' : ''}`}>{m.content}</div>
                {m.sender === 'bot' && !m.pending && typeof m.confidence === 'number' && (
                  <div className="msg-meta">
                    <span className={m.confidence < 0.55 ? 'conf-low' : 'conf-ok'}>
                      {(m.confidence * 100).toFixed(0)}% confidence
                    </span>
                  </div>
                )}
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        {/* Attachment chips */}
        {attachedDocs.length > 0 && (
          <div className="attachment-preview">
            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
              {attachedDocs.map(doc => (
                <div key={doc.id} className="attachment-chip">
                  <Paperclip size={12} />
                  <span>{doc.name}</span>
                  <button type="button" className="attachment-chip-remove" onClick={() => setAttachedDocs(prev => prev.filter(d => d.id !== doc.id))}><X size={13} /></button>
                </div>
              ))}
              <span className="attachment-scope-label">· Answers scoped to {attachedDocs.length} file{attachedDocs.length > 1 ? 's' : ''}</span>
            </div>
          </div>
        )}

        {/* Input */}
        {canAttach && (
          <input type="file" ref={fileInputRef} style={{ display: 'none' }}
            accept=".pdf,.txt,.docx,.md" onChange={onFileChange} />
        )}
        <form className="chat-input-row" onSubmit={sendMessage}>
          {canAttach && (
            <>
              <button type="button" className={`attach-btn${uploading ? ' uploading' : ''}`}
                disabled={uploading} onClick={() => fileInputRef.current?.click()} title="Upload new file">
                <Paperclip size={18} />
              </button>
              <select
                className="field-input"
                style={{ width: '110px', marginRight: '8px', padding: '0 8px', fontSize: '13px' }}
                value=""
                onChange={(e) => {
                  if (e.target.value === '') return;
                  const doc = documents.find(d => d.id === e.target.value);
                  if (doc && !attachedDocs.find(ad => ad.id === doc.id)) {
                    setAttachedDocs(prev => [...prev, { id: doc.id, name: doc.title }]);
                  }
                  e.target.value = '';
                }}
                title="Add a document to scope"
              >
                <option value="">+ Add Doc</option>
                {documents.filter(d => !attachedDocs.find(ad => ad.id === d.id)).map(d => <option key={d.id} value={d.id}>{d.title}</option>)}
              </select>
            </>
          )}
          <input
            className="chat-text-input"
            value={input} onChange={e => setInput(e.target.value)}
            placeholder={attachedDocs.length > 0 ? `Ask a question scoped to ${attachedDocs.length} document${attachedDocs.length > 1 ? 's' : ''}…` : 'Ask a question grounded in the knowledge base…'}
            autoComplete="off"
          />
          <button type="submit" className="send-btn" disabled={sending || !input.trim()}>
            <Send size={16} />
          </button>
        </form>
      </div>
    </div>
  );
}
