import { Navigate, Outlet, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

// Route spéciale admin: on se base sur un rôle renvoyé par le backend.
export default function AdminRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-b from-profolio-tealLight/20 via-white to-amber-50/40 text-slate-900">
        <div className="glass-panel px-8 py-6">Chargement de l’espace admin…</div>
      </div>
    );
  }

  if (!user) {
    // Pas connecté (ou token invalide) => rediriger vers login
    return <Navigate to="/login" replace />;
  }

  if (!['admin', 'super_admin'].includes(user.role)) {
    // Connecté mais rôle insuffisant : on n'envoie plus vers l'espace utilisateur
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-b from-profolio-tealLight/20 via-white to-amber-50/40 text-slate-900">
        <div className="glass-panel px-8 py-6 text-xs text-slate-800 text-center max-w-md">
          <div className="font-semibold text-sm mb-2">Accès admin refusé</div>
          <div className="text-slate-600 mb-3">
            Votre rôle actuel est : <span className="font-semibold">{user.role}</span>.
          </div>
          <div className="text-slate-600">
            Connectez-vous avec un compte <span className="font-semibold">admin</span> ou <span className="font-semibold">super_admin</span>.
          </div>
          <div className="mt-4">
            <Link to="/login" className="inline-flex px-3 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 transition-colors">
              Aller à la connexion
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return children || <Outlet />;
}

