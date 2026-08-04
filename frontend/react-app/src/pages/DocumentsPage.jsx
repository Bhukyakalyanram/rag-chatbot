import { useState, useEffect, useRef } from 'react';
import { UploadCloud, Trash2, RefreshCw, FileText, AlertTriangle, CheckCircle } from 'lucide-react';
import { api } from '../api';

function ConfirmModal({ message, onOk, onCancel }) {
  return (
    <div className="modal-overlay">
      <div className="modal-card">
        <div className="modal-header">
          <AlertTriangle size={20} className="modal-icon warning" />
          <h3>Confirm deletion</h3>
        </div>
        <p>{message}</p>
        <div className="modal-buttons">
          <button className="btn-ghost" onClick={onCancel}>Cancel</button>
          <button className="danger-btn" onClick={onOk}>Delete</button>
        </div>
      </div>
    </div>
  );
}

const STATUS_COLOR = { ready: 'success', processing: 'warning', pending: 'warning', failed: 'danger' };

export default function DocumentsPage() {
  const [docs,      setDocs]      = useState([]);
  const [loading,   setLoading]   = useState(true);
  const [uploading, setUploading] = useState(false);
  const [confirm,   setConfirm]   = useState(null);
  const [toast,     setToast]     = useState(null);

  // Form state
  const [title,     setTitle]    = useState('');
  const [file,      setFile]     = useState(null);

  const fileRef = useRef(null);

  const load = async () => {
    setLoading(true);
    try { setDocs(await api.listDocuments()); } catch {}
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const showToast = (msg, type = 'success') => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3500);
  };

  const handleFileChange = (e) => {
    const selected = e.target.files[0] || null;
    setFile(selected);
    // Auto-fill title from filename if empty
    if (selected && !title) {
      setTitle(selected.name.replace(/\.[^.]+$/, ''));
    }
  };

  const upload = async (e) => {
    e.preventDefault();
    if (!file || !title.trim()) return;

    const ext = file.name.split('.').pop().toLowerCase();
    const typeMap = { pdf: 'pdf', txt: 'text', md: 'text', docx: 'docx' };

    const fd = new FormData();
    fd.append('title', title.trim());
    fd.append('source_type', typeMap[ext] || 'text');
    fd.append('access_role', 'customer');
    fd.append('file', file);

    setUploading(true);
    try {
      await api.uploadDocument(fd);
      showToast('Document uploaded — processing in background');
      setTitle('');
      setFile(null);
      if (fileRef.current) fileRef.current.value = '';
      await load();
    } catch (err) {
      showToast(err.message, 'danger');
    } finally {
      setUploading(false);
    }
  };

  const remove = (doc) => {
    setConfirm({
      message: `Delete "${doc.title}"? This cannot be undone.`,
      onOk: async () => {
        setDocs(ds => ds.filter(d => d.id !== doc.id));
        setConfirm(null);
        try {
          await api.deleteDocument(doc.id);
          showToast('Document deleted');
        } catch (err) {
          showToast(err.message, 'danger');
          await load();
        }
      },
    });
  };

  return (
    <div className="page">
      {confirm && <ConfirmModal {...confirm} onCancel={() => setConfirm(null)} />}
      {toast && (
        <div className={`toast toast-${toast.type}`}>
          {toast.type === 'success' ? <CheckCircle size={15} /> : <AlertTriangle size={15} />}
          {toast.msg}
        </div>
      )}

      <div className="page-header">
        <h1 className="page-title"><FileText size={22} /> Document Hub</h1>
        <button className="btn-icon" onClick={load} title="Refresh"><RefreshCw size={16} /></button>
      </div>

      {/* Upload form */}
      <div className="card upload-card">
        <h2 className="card-title">Upload Document</h2>
        <form className="upload-form" onSubmit={upload}>
          <input
            className="field-input"
            placeholder="Document title"
            value={title}
            onChange={e => setTitle(e.target.value)}
            required
          />

          {/* File picker — properly wired to state */}
          <label className="file-label">
            <UploadCloud size={16} />
            <span>{file ? file.name : 'Choose file (.pdf .txt .docx .md)'}</span>
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.txt,.docx,.md"
              style={{ display: 'none' }}
              onChange={handleFileChange}
            />
          </label>

          <button type="submit" className="btn-primary" disabled={uploading || !file || !title.trim()}>
            {uploading
              ? <><span className="btn-spinner" /> Uploading…</>
              : <><UploadCloud size={15} /> Upload</>
            }
          </button>
        </form>
      </div>

      {/* Document list */}
      <div className="card">
        <h2 className="card-title">Documents ({docs.length})</h2>
        {loading ? (
          <div className="table-loading"><span className="spinner" /></div>
        ) : docs.length === 0 ? (
          <p className="empty-msg">No documents uploaded yet.</p>
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Title</th><th>Type</th><th>Status</th><th>Uploaded</th><th />
                </tr>
              </thead>
              <tbody>
                {docs.map(d => (
                  <tr key={d.id}>
                    <td className="td-primary">{d.title}</td>
                    <td><span className="badge">{d.source_type}</span></td>
                    <td><span className={`badge badge-${STATUS_COLOR[d.status] || 'muted'}`}>{d.status}</span></td>
                    <td className="td-muted">{new Date(d.created_at).toLocaleDateString()}</td>
                    <td>
                      <button className="icon-btn danger" onClick={() => remove(d)} title="Delete">
                        <Trash2 size={15} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
