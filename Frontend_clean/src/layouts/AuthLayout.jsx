import { Outlet, Link } from 'react-router-dom';
import { motion } from 'framer-motion';

export default function AuthLayout() {
  return (
    <div className="min-h-screen flex bg-gradient-to-b from-white via-profolio-tealLight/10 to-amber-50/40 text-slate-900">
      <div className="hidden md:flex w-1/2 bg-gradient-to-br from-profolio-tealLight/25 via-white to-profolio-teal/10 items-center justify-center p-10">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="max-w-md space-y-4"
        >
          <h1 className="text-3xl font-semibold leading-tight">
            Vos CV & portfolios,
            <br />
            en quelques minutes.
          </h1>
          <p className="text-sm text-slate-600">
            Profolio centralise vos expériences, projets et compétences dans des templates élégants prêts à être
            partagés en un lien ou exportés en PDF.
          </p>
        </motion.div>
      </div>
      <div className="flex-1 flex flex-col justify-center px-6 py-10">
        <Link to="/" className="mb-8 inline-flex items-center gap-2 text-sm text-slate-700 hover:text-profolio-tealDark">
          <span className="h-7 w-7 rounded-lg bg-profolio-tealLight/90 flex items-center justify-center text-slate-900 font-semibold">
            P
          </span>
          <span>Retour à l’accueil</span>
        </Link>
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
          className="max-w-md w-full glass-panel p-6"
        >
          <Outlet />
        </motion.div>
      </div>
    </div>
  );
}

