import { Outlet, Link } from 'react-router-dom';
import { motion } from 'framer-motion';

// Astuce : place le fichier du logo dans `public/profolio-logo.png`
// puis l'`img` ci-dessous utilisera automatiquement ce visuel.

export default function PublicLayout() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-white via-profolio-tealLight/10 to-amber-50/40 text-slate-900">
      <header className="max-w-6xl mx-auto flex items-center justify-between py-6 px-4">
        <Link to="/" className="flex items-center gap-2">
          <div className="h-12 w-12 rounded-2xl bg-white/70 flex items-center justify-center shadow-soft overflow-hidden border border-slate-200/70">
            <img
              src="/profolio-logo.png"
              alt="Logo Profolio"
              className="w-10 h-10 object-contain"
            />
          </div>
          <span className="font-semibold text-lg tracking-tight">
            <span className="text-profolio-teal">PRO</span>
            <span className="text-slate-900">FOLIO</span>
          </span>
        </Link>
        <nav className="flex items-center gap-4 text-sm text-slate-700">
          <Link to="/login" className="hover:text-profolio-tealDark transition-colors">
            Connexion
          </Link>
          <Link
            to="/register"
            className="px-4 py-2 rounded-full bg-gradient-to-r from-profolio-orange to-profolio-tealLight text-slate-900 font-medium hover:opacity-95 transition-opacity shadow-soft"
          >
            Commencer gratuitement
          </Link>
        </nav>
      </header>
      <motion.main
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
        className="max-w-6xl mx-auto px-4 pb-12"
      >
        <Outlet />
      </motion.main>
      <footer className="mt-10 border-t border-slate-200/70 bg-white/50 backdrop-blur-xl">
        <div className="max-w-6xl mx-auto px-4 py-8">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div className="space-y-2">
              <div className="text-sm font-semibold flex items-center gap-2">
                <span className="inline-block h-2 w-2 rounded-full bg-profolio-tealLight" />
                Profolio
              </div>
              <p className="text-xs text-slate-600 max-w-md">
                Plateforme SaaS pour générer des CV et portfolios modernes. Toutes les actions passent par une API
                REST (frontend découplé du backend).
              </p>
            </div>

            <div className="flex flex-col sm:flex-row gap-3 sm:gap-4 items-start sm:items-center">
              <Link
                to="/register"
                className="px-4 py-2 rounded-full bg-gradient-to-r from-profolio-orange to-profolio-tealLight text-slate-900 text-xs font-medium hover:opacity-95 transition-opacity shadow-soft"
              >
                Commencer gratuitement
              </Link>
              <div className="text-[11px] text-slate-500">
                © {new Date().getFullYear()} Profolio • Frontend API-ready
              </div>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

