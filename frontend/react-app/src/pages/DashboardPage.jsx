import { useState, useEffect } from 'react';
import { BarChart3, RefreshCw, MessageSquare, FileText, Users, Star } from 'lucide-react';
import { api } from '../api';

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className={`stat-card stat-${color}`}>
      <div className="stat-icon"><Icon size={20} /></div>
      <div className="stat-body">
        <div className="stat-value">{value ?? '—'}</div>
        <div className="stat-label">{label}</div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try { setSummary(await api.getSummary()); } catch {}
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  return (
    <div className="page">
      <div className="page-header">
        <h1 className="page-title"><BarChart3 size={22} /> Overview</h1>
        <button className="btn-icon" onClick={load}><RefreshCw size={16} /></button>
      </div>

      {loading ? (
        <div className="table-loading"><span className="spinner" /></div>
      ) : (
        <>
          <div className="stats-grid">
            <StatCard icon={MessageSquare} label="Total conversations" value={summary?.total_conversations} color="primary" />
            <StatCard icon={FileText}      label="Total documents"     value={summary?.total_documents}     color="indigo"  />
            <StatCard icon={Users}         label="Total users"         value={summary?.total_users}         color="cyan"    />
            <StatCard icon={Star}          label="Avg confidence"
              value={summary?.avg_confidence != null ? `${(summary.avg_confidence * 100).toFixed(1)}%` : '—'}
              color="emerald" />
          </div>

          {summary?.recent_activity?.length > 0 && (
            <div className="card">
              <h2 className="card-title">Recent Activity</h2>
              <div className="activity-list">
                {summary.recent_activity.map((a, i) => (
                  <div key={i} className="activity-item">
                    <div className="activity-dot" />
                    <div className="activity-text">{a.description || JSON.stringify(a)}</div>
                    <div className="td-muted">{a.timestamp ? new Date(a.timestamp).toLocaleString() : ''}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
