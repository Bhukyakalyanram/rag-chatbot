import { NavLink, useNavigate } from 'react-router-dom';
import { MessageSquare, FileText, ClipboardList, Users, BarChart3, LogOut, Bot } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const PRIVILEGED = ['admin', 'manager'];

const NAV_ITEMS = [
  { to: '/chat',      icon: MessageSquare, label: 'Chat' },
  { to: '/documents', icon: FileText,      label: 'Documents',    roles: PRIVILEGED },
  { to: '/review',    icon: ClipboardList, label: 'Review Queue', roles: PRIVILEGED },
  { to: '/users',     icon: Users,         label: 'Users',        roles: PRIVILEGED },
  { to: '/dashboard', icon: BarChart3,     label: 'Overview',     roles: PRIVILEGED },
];

export default function AppShell({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => { logout(); navigate('/login'); };
  const roleName = user?.role?.name ?? '';
  const isPrivileged = PRIVILEGED.includes(roleName);

  return (
    <div className="shell">
      {/* ── Sidebar ── */}
      <aside className="sidebar">
        <div className="sidebar-brand">
          <Bot size={22} className="brand-icon" />
          <span className="brand-name">KB Chat</span>
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.filter(item => !item.roles || isPrivileged).map(({ to, icon: Icon, label }) => (
            <NavLink key={to} to={to} className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}>
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="user-chip">
            <div className="user-avatar">{(user?.name?.[0] ?? '?').toUpperCase()}</div>
            <div className="user-info">
              <span className="user-name">{user?.name}</span>
              <span className="user-role">{roleName}</span>
            </div>
          </div>
          <button className="logout-btn" onClick={handleLogout} title="Sign out">
            <LogOut size={16} />
          </button>
        </div>
      </aside>

      {/* ── Main content ── */}
      <main className="shell-main">{children}</main>
    </div>
  );
}
