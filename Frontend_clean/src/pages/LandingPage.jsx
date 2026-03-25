import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { BrandMark } from '../components/brand/BrandMark';
import * as adminService from '../services/adminService';
import { config } from '../config';

// Landing page marketing avec mise en avant des templates gratuits/premium.

export default function LandingPage() {
  const [templates, setTemplates] = useState([]);

  const apiOrigin = (() => {
    // `apiBaseUrl` est typiquement ".../api" ; les médias sont servis sur l'origine ("/media/...").
    const raw = String(config.apiBaseUrl || '').trim();
    const withoutApi = raw.replace(/\/api\/?$/i, '');
    return withoutApi || raw;
  })();

  const toAbsoluteMediaUrl = (maybeUrl) => {
    const u = String(maybeUrl || '').trim();
    if (!u) return null;
    if (u.startsWith('http://') || u.startsWith('https://')) return u;
    if (u.startsWith('/')) return `${apiOrigin}${u}`;
    return `${apiOrigin}/${u}`;
  };

  useEffect(() => {
    adminService
      .listPublicTemplatePreviews()
      .then((data) => {
        const normalized = (data || []).map((t) => ({
          ...t,
          preview_image: toAbsoluteMediaUrl(t?.preview_image),
        }));
        setTemplates(normalized.slice(0, 6));
      })
      .catch(() => {
        // fallback local si API indisponible
        setTemplates([
          { id: 'modern', name: 'Modern Pro', tier: 'premium', preview_image: null },
          { id: 'classic', name: 'Classic Clean', tier: 'free', preview_image: null },
          { id: 'creative', name: 'Creative Gradient', tier: 'premium', preview_image: null },
          { id: 'ca-christine', name: 'CA Christine', tier: 'free', preview_image: null }
        ]);
      });
  }, []);

  return (
    <div className="py-10">
      <div className="max-w-3xl mb-8 flex items-center gap-3">
        <BrandMark size="sm" />
        <div className="space-y-0.5">
          <div className="text-xs font-semibold text-slate-700">Profolio SaaS</div>
          <div className="text-[11px] text-slate-500">CV + portfolio en ligne, prêts pour API REST</div>
        </div>
      </div>
      <section className="grid md:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)] gap-10 items-center">
        <div className="space-y-6">
          <motion.h1
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="text-3xl md:text-5xl font-semibold leading-tight"
          >
            Créez des CV & portfolios
            <span className="block text-transparent bg-clip-text bg-gradient-to-r from-profolio-green to-profolio-purple">
              qui convertissent vraiment.
            </span>
          </motion.h1>
          <p className="text-sm md:text-base text-slate-400 max-w-xl">
            Profolio vous aide à transformer vos expériences en un profil percutant, en quelques minutes. Des
            templates modernes, un lien unique, un export PDF prêt à envoyer.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link
              to="/register"
              className="px-5 py-3 rounded-full bg-gradient-to-r from-profolio-orange to-profolio-tealLight text-slate-900 text-sm font-medium shadow-soft hover:opacity-95 transition-opacity"
            >
              Commencer gratuitement
            </Link>
            <Link
              to="/login"
              className="px-4 py-3 rounded-full border border-slate-700/80 text-sm text-slate-700 hover:border-profolio-purple hover:text-profolio-purple transition-colors"
            >
              J’ai déjà un compte
            </Link>
          </div>
          <div className="flex items-center gap-4 text-xs text-slate-500">
            <span className="h-2 w-2 rounded-full bg-profolio-teal" />
            <span>Aucun backend requis en local – tout passe par API REST.</span>
          </div>
        </div>
        <motion.div
          initial={{ opacity: 0, scale: 0.96, y: 10 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="glass-panel p-4 md:p-6 space-y-4"
        >
          <div className="flex justify-between items-center text-xs text-slate-400">
            <span>Preview de templates</span>
            <span>Gratuits & Premium</span>
          </div>
          <div className="grid grid-cols-3 gap-3">
            {templates.map((tpl, idx) => (
              <div
                key={tpl.id || idx}
                className="group relative rounded-xl bg-white/70 overflow-hidden border border-slate-200/70 hover:border-profolio-teal/50 transition-colors cursor-pointer"
              >
                {tpl.preview_image ? (
                  <img
                    src={tpl.preview_image}
                    alt={tpl.name}
                    className="h-20 md:h-24 w-full object-cover opacity-90 group-hover:opacity-100 transition-opacity"
                  />
                ) : (
                  <div
                    className="h-20 md:h-24 bg-gradient-to-br from-profolio-purple to-profolio-green opacity-80 group-hover:opacity-100 transition-opacity"
                  />
                )}
                <div className="px-2.5 py-2">
                  <div className="text-xs font-medium truncate">{tpl.name}</div>
                  <div className="text-[10px] text-slate-400 uppercase mt-0.5">
                    {tpl.tier === 'premium' ? 'Premium' : 'Gratuit'}
                  </div>
                </div>
                {tpl.tier === 'premium' && (
                  <span className="absolute top-1 right-1 text-[9px] px-1.5 py-0.5 rounded-full bg-profolio-orange/15 border border-profolio-orange/40 text-profolio-tealDark">
                    Premium
                  </span>
                )}
              </div>
            ))}
          </div>
        </motion.div>
      </section>
    </div>
  );
}

