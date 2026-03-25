import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { useAuth } from '../context/AuthContext';

export default function DashboardLayout({ admin = false }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-white via-profolio-tealLight/10 to-amber-50/40 text-slate-900 flex">
      <aside className="hidden md:flex w-64 flex-col border-r border-slate-200/70 bg-white/60 backdrop-blur-xl">
        <div className="px-5 py-4 border-b border-slate-200/70 flex items-center gap-2">
          <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-profolio-tealLight to-profolio-purple/80 flex items-center justify-center text-slate-900 font-semibold">
            P
          </div>
          <div>
            <div className="text-sm font-semibold">Profolio</div>
            <div className="text-[11px] text-slate-500">
              {admin ? 'Admin dashboard' : 'Espace créateur'}
            </div>
          </div>
        </div>
        <nav className="flex-1 px-3 py-4 text-sm space-y-1">
          {!admin && (
            <>
              <NavLink
                to="/app"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-lg transition-colors ${
                    isActive ? 'bg-profolio-tealLight/25 text-profolio-tealDark' : 'text-slate-700 hover:bg-profolio-tealLight/15'
                  }`
                }
              >
                Tableau de bord
              </NavLink>
              <NavLink
                to="/app/cv-modern"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-lg transition-colors ${
                    isActive ? 'bg-profolio-tealLight/25 text-profolio-tealDark' : 'text-slate-700 hover:bg-profolio-tealLight/15'
                  }`
                }
              >
                Template Moderne PDF
              </NavLink>
            </>
          )}
          {admin && (
            <>
              <NavLink
                to="/admin"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-lg transition-colors ${
                    isActive
                      ? 'bg-profolio-purple/15 text-profolio-purple'
                      : 'text-slate-700 hover:bg-profolio-purple/10'
                  }`
                }
              >
                Vue globale
              </NavLink>
              <NavLink
                to="/admin/unlock-requests"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-lg transition-colors ${
                    isActive
                      ? 'bg-profolio-purple/15 text-profolio-purple'
                      : 'text-slate-700 hover:bg-profolio-purple/10'
                  }`
                }
              >
                Déverrouillage
              </NavLink>
              <NavLink
                to="/admin/templates"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-lg transition-colors ${
                    isActive
                      ? 'bg-profolio-purple/15 text-profolio-purple'
                      : 'text-slate-700 hover:bg-profolio-purple/10'
                  }`
                }
              >
                Templates & habilitations
              </NavLink>
              <NavLink
                to="/admin/users"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-lg transition-colors ${
                    isActive
                      ? 'bg-profolio-purple/15 text-profolio-purple'
                      : 'text-slate-700 hover:bg-profolio-purple/10'
                  }`
                }
              >
                Gestion utilisateurs
              </NavLink>
              <NavLink
                to="/admin/audit-logs"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-lg transition-colors ${
                    isActive
                      ? 'bg-profolio-purple/15 text-profolio-purple'
                      : 'text-slate-700 hover:bg-profolio-purple/10'
                  }`
                }
              >
                Audits
              </NavLink>
              <NavLink
                to="/admin/rbac"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3 py-2 rounded-lg transition-colors ${
                    isActive
                      ? 'bg-profolio-purple/15 text-profolio-purple'
                      : 'text-slate-700 hover:bg-profolio-purple/10'
                  }`
                }
              >
                RBAC permissions
              </NavLink>
            </>
          )}
        </nav>
        <div className="px-4 py-4 border-t border-slate-200/70 text-xs text-slate-600 space-y-1">
          <div className="truncate">{user?.email}</div>
          <button
            onClick={handleLogout}
            className="text-left text-slate-600 hover:text-profolio-orange transition-colors"
          >
            Se déconnecter
          </button>
        </div>
      </aside>
      <div className="flex-1 flex flex-col">
        <header className="h-14 border-b border-slate-200/70 flex items-center justify-between px-4 md:px-8 bg-white/60 backdrop-blur-xl">
          <div className="text-sm font-medium">
            {admin ? 'Dashboard admin Profolio' : 'Vos CV & Portfolios'}
          </div>
        </header>
        <motion.main
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25 }}
          className="flex-1 p-4 md:p-8"
        >
          <Outlet />
        </motion.main>
      </div>
    </div>
  );
}

