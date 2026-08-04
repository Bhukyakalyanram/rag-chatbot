import { useState, useEffect } from 'react';
import { Users, RefreshCw, Shield } from 'lucide-react';
import { api } from '../api';

const ROLE_COLORS = { admin: 'danger', manager: 'warning', staff: 'primary', customer: 'muted' };

export default function UsersPage() {
  const [users,   setUsers]   = useState([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try { setUsers(await api.listUsers()); } catch {}
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const toggleActive = async (user) => {
    try {
      const updated = await api.updateUser(user.id, { is_active: !user.is_active });
      setUsers(us => us.map(u => u.id === updated.id ? updated : u));
    } catch {}
  };

  const updateRole = async (user, newRole) => {
    try {
      const updated = await api.updateUser(user.id, { role: newRole });
      setUsers(us => us.map(u => u.id === updated.id ? updated : u));
    } catch (err) {
      alert(`Failed to update role: ${err.message}`);
    }
  };

  return (
    <div className="page">
      <div className="page-header">
        <h1 className="page-title"><Users size={22} /> Users</h1>
        <button className="btn-icon" onClick={load}><RefreshCw size={16} /></button>
      </div>

      <div className="card">
        {loading ? (
          <div className="table-loading"><span className="spinner" /></div>
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr><th>Name</th><th>Email</th><th>Department</th><th>Role</th><th>Status</th><th /></tr>
              </thead>
              <tbody>
                {users.map(u => (
                  <tr key={u.id}>
                    <td className="td-primary">
                      <div className="user-row">
                        <div className="user-avatar-sm">{(u.name[0] || '?').toUpperCase()}</div>
                        {u.name}
                      </div>
                    </td>
                    <td className="td-muted">{u.email}</td>
                    <td className="td-muted">{u.department || '—'}</td>
                    <td>
                      <select
                        className="field-input"
                        style={{ padding: '4px 8px', fontSize: '12px', height: 'auto', width: '100px' }}
                        value={u.role?.name || ''}
                        onChange={(e) => updateRole(u, e.target.value)}
                        disabled={u.email === 'admin@kb-chatbot.com'}
                      >
                        <option value="admin">Admin</option>
                        <option value="manager">Manager</option>
                        <option value="staff">Staff</option>
                        <option value="customer">Customer</option>
                      </select>
                    </td>
                    <td>
                      <span className={`badge badge-${u.is_active ? 'success' : 'danger'}`}>
                        {u.is_active ? 'Active' : 'Disabled'}
                      </span>
                    </td>
                    <td>
                      <button
                        className={`btn-sm ${u.is_active ? 'btn-danger-outline' : 'btn-success-outline'}`}
                        onClick={() => toggleActive(u)}
                      >
                        {u.is_active ? 'Disable' : 'Enable'}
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
