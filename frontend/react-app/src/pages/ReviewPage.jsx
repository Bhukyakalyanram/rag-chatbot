import { useState, useEffect } from 'react';
import { ClipboardList, RefreshCw, CheckCircle, AlertTriangle } from 'lucide-react';
import { api } from '../api';

export default function ReviewPage() {
  const [items,     setItems]     = useState([]);
  const [loading,   setLoading]   = useState(true);
  const [include,   setInclude]   = useState(false);

  const load = async () => {
    setLoading(true);
    try { setItems(await api.listReviewQueue(include)); } catch {}
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, [include]);

  const resolve = async (messageId) => {
    try {
      await api.resolveReview(messageId);
      setItems(its => its.map(i => i.message_id === messageId ? { ...i, reviewed: true } : i));
    } catch {}
  };

  return (
    <div className="page">
      <div className="page-header">
        <h1 className="page-title"><ClipboardList size={22} /> Review Queue</h1>
        <div className="page-actions">
          <label className="toggle-label">
            <input type="checkbox" checked={include} onChange={e => setInclude(e.target.checked)} />
            <span>Show reviewed</span>
          </label>
          <button className="btn-icon" onClick={load}><RefreshCw size={16} /></button>
        </div>
      </div>

      <div className="card">
        {loading ? (
          <div className="table-loading"><span className="spinner" /></div>
        ) : items.length === 0 ? (
          <p className="empty-msg">No items in the review queue.</p>
        ) : (
          <div className="review-list">
            {items.map(item => (
              <div key={item.message_id} className={`review-item${item.reviewed ? ' reviewed' : ''}`}>
                <div className="review-content">
                  {item.context_question && (
                    <div className="review-context" style={{ marginBottom: '8px', padding: '8px', backgroundColor: 'rgba(0,0,0,0.03)', borderRadius: '4px', borderLeft: '3px solid #ccc' }}>
                      <strong style={{ fontSize: '11px', textTransform: 'uppercase', color: '#666' }}>User asked:</strong>
                      <p style={{ margin: '4px 0 0 0', fontSize: '13px', color: '#444' }}>{item.context_question}</p>
                    </div>
                  )}
                  <p className="review-text"><strong>Bot answered:</strong> {item.content}</p>
                  <div className="review-meta">
                    <span className="td-muted">{new Date(item.created_at).toLocaleString()}</span>
                    {item.confidence_score != null && (
                      <span className="badge">{(item.confidence_score * 100).toFixed(0)}% conf</span>
                    )}
                    {item.negative_feedback_count > 0 && (
                      <span className="badge badge-danger">{item.negative_feedback_count} negative</span>
                    )}
                    {item.reviewed && <span className="badge badge-success">Reviewed</span>}
                  </div>
                </div>
                {!item.reviewed && (
                  <button className="btn-success-sm" onClick={() => resolve(item.message_id)}>
                    <CheckCircle size={14} /> Resolve
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
