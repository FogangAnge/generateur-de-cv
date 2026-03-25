import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import * as cvService from '../../services/cvService';
import * as portfolioService from '../../services/portfolioService';
import { useUI } from '../../context/UIContext';
import { BrandMark } from '../../components/brand/BrandMark';

// Dashboard utilisateur avec liste de CV / portfolios et actions rapides.

export default function DashboardPage() {
  const [cvs, setCvs] = useState([]);
  const [portfolios, setPortfolios] = useState([]);
  const [loading, setLoading] = useState(true);
  const { addToast } = useUI();
  const navigate = useNavigate();

  useEffect(() => {
    const load = async () => {
      try {
        const [cvList, portfolioList] = await Promise.all([
          cvService.listCVs(),
          portfolioService.listPortfolios()
        ]);
        setCvs(cvList || []);
        setPortfolios(portfolioList || []);
      } catch (e) {
        addToast({
          title: 'Erreur de chargement',
          message: 'Impossible de récupérer vos CV pour le moment.'
        });
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [addToast]);

  const handleCreateCV = async () => {
    try {
      const draft = await cvService.createCV({
        title: 'Nouveau CV',
        templateKey: 'modern',
        sections: []
      });
      addToast({ title: 'Brouillon créé', message: 'Commencez à éditer votre CV.' });
      navigate(`/app/cv/${draft.id}`);
    } catch (e) {
      const data = e?.response?.data;
      let msg = "Impossible de créer un nouveau CV.";
      if (typeof data === 'string' && data.trim()) msg = data.trim();
      else if (data?.detail) msg = data.detail;
      else if (data?.non_field_errors?.[0]) msg = data.non_field_errors[0];
      else if (data?.template?.[0]) msg = `Template: ${data.template[0]}`;
      addToast({ title: 'Erreur', message: msg });
    }
  };

  const handleExport = async (id) => {
    try {
      const blob = await cvService.exportCVToPdf(id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'profolio-cv.pdf';
      a.click();
      window.URL.revokeObjectURL(url);
      addToast({ title: 'Export lancé', message: 'Votre PDF est en cours de génération.' });
    } catch (e) {
      addToast({ title: 'Export impossible', message: 'Réessayez plus tard.' });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <BrandMark size="sm" />
            <div className="space-y-0.5">
              <div className="text-xs font-semibold text-slate-700">Votre espace Profolio</div>
              <div className="text-[11px] text-slate-500">Vos CV, portfolios et exports PDF</div>
            </div>
          </div>
          <h1 className="text-xl font-semibold">Tableau de bord</h1>
          <p className="text-xs text-slate-400 mt-1">
            Gérez vos CV, portfolios et exports PDF. Toutes les actions appellent votre backend via API REST.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={handleCreateCV}
            className="px-4 py-2 rounded-lg bg-profolio-green text-slate-950 text-sm font-medium hover:bg-profolio-greenDark transition-colors"
          >
            Créer un CV
          </button>
          <Link
            to="/app/cv-modern"
            className="px-4 py-2 rounded-lg bg-slate-100 text-slate-900 text-sm font-medium hover:bg-slate-200 transition-colors"
          >
            Template Moderne PDF
          </Link>
        </div>
      </div>

      <div className="grid md:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)] gap-5">
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-panel p-4 space-y-3"
        >
          <div className="flex items-center justify-between text-sm">
            <span className="font-medium">Vos CV</span>
            <span className="text-xs text-slate-500">{cvs.length} document(s)</span>
          </div>
          {loading ? (
            <div className="text-xs text-slate-400">Chargement…</div>
          ) : cvs.length === 0 ? (
            <div className="text-xs text-slate-400">
              Aucun CV pour l’instant. Créez-en un nouveau pour démarrer.
            </div>
          ) : (
            <div className="space-y-2">
              {cvs.map((cv) => (
                <motion.div
                  key={cv.id}
                  whileHover={{ scale: 1.01, y: -1 }}
                  className="flex items-center justify-between px-3 py-2 rounded-lg bg-white/60 border border-slate-200/70 hover:border-profolio-teal/50 transition-colors text-xs"
                >
                  <div className="space-y-0.5">
                    <div className="font-medium">{cv.title}</div>
                    <div className="text-[11px] text-slate-500">
                      Dernière mise à jour : {cv.updatedAt ? new Date(cv.updatedAt).toLocaleDateString() : '—'}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Link
                      to={`/app/cv/${cv.id}`}
                      className="px-2 py-1 rounded-md bg-slate-100 hover:bg-slate-200 text-[11px]"
                    >
                      Modifier
                    </Link>
                    <button
                      onClick={() => handleExport(cv.id)}
                      className="px-2 py-1 rounded-md bg-profolio-green/10 text-profolio-green text-[11px] hover:bg-profolio-green/20"
                    >
                      Exporter PDF
                    </button>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.05 }}
          className="glass-panel p-4 space-y-3"
        >
          <div className="flex items-center justify-between text-sm">
            <span className="font-medium">Portfolios publics</span>
            <span className="text-xs text-slate-500">{portfolios.length} lien(s)</span>
          </div>
          {loading ? (
            <div className="text-xs text-slate-400">Chargement…</div>
          ) : portfolios.length === 0 ? (
            <div className="text-xs text-slate-400">
              Aucun portfolio public. Vous pourrez en générer depuis l’éditeur de CV.
            </div>
          ) : (
            <div className="space-y-2 text-xs">
              {portfolios.map((p) => (
                <a
                  key={p.id}
                  href={p.publicUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="block px-3 py-2 rounded-lg bg-white/60 border border-slate-200/70 hover:border-profolio-purple/50 hover:bg-slate-100 transition-colors"
                >
                  <div className="font-medium truncate">{p.title}</div>
                  <div className="text-[11px] text-slate-500 truncate">{p.publicUrl}</div>
                </a>
              ))}
            </div>
          )}
        </motion.div>
      </div>
    </div>
  );
}

