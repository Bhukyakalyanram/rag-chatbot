import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import AppShell       from './components/AppShell';
import LoginPage      from './pages/LoginPage';
import RegisterPage   from './pages/RegisterPage';
import ChatPage       from './pages/ChatPage';
import DocumentsPage  from './pages/DocumentsPage';
import ReviewPage     from './pages/ReviewPage';
import UsersPage      from './pages/UsersPage';
import DashboardPage  from './pages/DashboardPage';

const PRIVILEGED = ['admin', 'manager'];

function AppRoutes() {
  const { user, loading } = useAuth();
  if (loading) return <div className="page-loading"><span className="spinner" /></div>;

  return (
    <Routes>
      {/* Public */}
      <Route path="/login"    element={user ? <Navigate to="/chat" /> : <LoginPage />} />
      <Route path="/register" element={user ? <Navigate to="/chat" /> : <RegisterPage />} />

      {/* Protected — all authenticated users */}
      <Route element={<ProtectedRoute />}>
        <Route path="/chat" element={<AppShell><ChatPage /></AppShell>} />
      </Route>

      {/* Protected — privileged only */}
      <Route element={<ProtectedRoute roles={PRIVILEGED} />}>
        <Route path="/documents" element={<AppShell><DocumentsPage /></AppShell>} />
        <Route path="/review"    element={<AppShell><ReviewPage /></AppShell>} />
        <Route path="/users"     element={<AppShell><UsersPage /></AppShell>} />
        <Route path="/dashboard" element={<AppShell><DashboardPage /></AppShell>} />
      </Route>

      {/* Catch-all */}
      <Route path="*" element={<Navigate to={user ? '/chat' : '/login'} replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
