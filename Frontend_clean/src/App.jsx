import { Routes, Route } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/auth/LoginPage';
import RegisterPage from './pages/auth/RegisterPage';
import DashboardPage from './pages/dashboard/DashboardPage';
import CVEditorPage from './pages/cv/CVEditorPage';
import ModernCVPlaygroundPage from './pages/cv/ModernCVPlaygroundPage';
import PublicPortfolioPage from './pages/portfolio/PublicPortfolioPage';
import AdminDashboardPage from './pages/admin/AdminDashboardPage';
import UnlockRequestsPage from './pages/admin/UnlockRequestsPage';
import TemplatesPage from './pages/admin/TemplatesPage';
import UsersPage from './pages/admin/UsersPage';
import AuditLogsPage from './pages/admin/AuditLogsPage';
import RBACPage from './pages/admin/RBACPage';
import NotFoundPage from './pages/NotFoundPage';
import AuthLayout from './layouts/AuthLayout';
import DashboardLayout from './layouts/DashboardLayout';
import PublicLayout from './layouts/PublicLayout';
import ProtectedRoute from './components/routing/ProtectedRoute';
import AdminRoute from './components/routing/AdminRoute';
import ToastContainer from './components/ui/ToastContainer';

function App() {
  return (
    <>
      <Routes>
        <Route element={<PublicLayout />}>
          <Route path="/" element={<LandingPage />} />
          <Route path="/p/:slug" element={<PublicPortfolioPage />} />
        </Route>

        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>

        <Route
          element={
            <ProtectedRoute>
              <DashboardLayout />
            </ProtectedRoute>
          }
        >
          <Route path="/app" element={<DashboardPage />} />
          <Route path="/app/cv/:id" element={<CVEditorPage />} />
          <Route path="/app/cv-modern" element={<ModernCVPlaygroundPage />} />
        </Route>

        <Route
          element={
            <AdminRoute>
              <DashboardLayout admin />
            </AdminRoute>
          }
        >
          <Route path="/admin" element={<AdminDashboardPage />} />
          <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
          <Route path="/admin/unlock-requests" element={<UnlockRequestsPage />} />
          <Route path="/admin/templates" element={<TemplatesPage />} />
          <Route path="/admin/users" element={<UsersPage />} />
          <Route path="/admin/audit-logs" element={<AuditLogsPage />} />
          <Route path="/admin/rbac" element={<RBACPage />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
      <ToastContainer />
    </>
  );
}

export default App;

