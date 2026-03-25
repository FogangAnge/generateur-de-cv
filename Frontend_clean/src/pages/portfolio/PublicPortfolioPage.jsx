import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import * as portfolioService from '../../services/portfolioService';
import { BrandMark } from '../../components/brand/BrandMark';

// Page publique du portfolio, accessible via un slug unique.
// Le backend doit renvoyer les infos publiques + éventuellement une URL de QR code.

export default function PublicPortfolioPage() {
  const { slug } = useParams();
  const [portfolio, setPortfolio] = useState(null);
  const [qrUrl, setQrUrl] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const data = await portfolioService.getPortfolio(slug);
        setPortfolio(data);
        setQrUrl(data.qrCodeUrl || '');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [slug]);

  if (loading) {
    return <div className="min-h-[60vh] flex items-center justify-center text-xs text-slate-400">Chargement…</div>;
  }

  if (!portfolio) {
    return <div className="min-h-[60vh] flex items-center justify-center text-xs text-slate-400">Portfolio introuvable.</div>;
  }

  return (
    <div className="min-h-[70vh] flex flex-col md:flex-row gap-6">
      <motion.div
        initial={{ opacity: 0, x: -10 }}
        animate={{ opacity: 1, x: 0 }}
        className="flex-1 glass-panel p-6 space-y-4"
      >
        <div>
          <div className="flex items-center gap-3 mb-2">
            <BrandMark size="sm" />
            <h1 className="text-2xl font-semibold">{portfolio.ownerName}</h1>
          </div>
          <p className="text-sm text-slate-500">{portfolio.headline}</p>
        </div>
        <div className="space-y-3 text-sm">
          {portfolio.projects?.map((project) => (
            <motion.a
              key={project.id}
              href={project.url}
              target="_blank"
              rel="noreferrer"
              whileHover={{ y: -2, scale: 1.01 }}
              className="block rounded-lg border border-slate-200 bg-white/70 p-3 group hover:border-profolio-teal/40 transition-colors"
            >
              <div className="flex items-center justify-between gap-2 mb-1">
                <span className="font-medium text-slate-900 group-hover:text-profolio-tealDark transition-colors">
                  {project.title}
                </span>
                <span className="text-[10px] text-slate-500 group-hover:text-profolio-tealDark transition-colors">
                  Voir le projet
                </span>
              </div>
              <p className="text-xs text-slate-400">{project.description}</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {(project.techStack || []).map((tech) => (
                  <span
                    key={tech}
                    className="px-2 py-0.5 rounded-full bg-slate-100 text-[10px] text-slate-700 group-hover:bg-profolio-purple/15 group-hover:text-profolio-purple transition-colors"
                  >
                    {tech}
                  </span>
                ))}
              </div>
            </motion.a>
          ))}
        </div>
      </motion.div>

      <motion.aside
        initial={{ opacity: 0, x: 10 }}
        animate={{ opacity: 1, x: 0 }}
        className="w-full md:w-64 glass-panel p-4 flex flex-col items-center justify-between gap-4"
      >
        <div className="text-center text-xs text-slate-600">
          <div className="font-medium text-slate-700 mb-1">Scanner pour accéder au portfolio</div>
          <p>Le QR code est généré côté backend à partir de l’URL publique.</p>
        </div>
        <div className="w-40 h-40 rounded-xl bg-white/70 flex items-center justify-center border border-slate-200">
          {qrUrl ? (
            <img src={qrUrl} alt="QR code portfolio" className="w-full h-full object-contain" />
          ) : (
            <span className="text-[10px] text-slate-500">QR code non disponible</span>
          )}
        </div>
        <a
          href={portfolio.publicUrl}
          target="_blank"
          rel="noreferrer"
          className="text-[11px] mt-1 text-profolio-tealDark hover:text-profolio-teal truncate w-full text-center"
        >
          {portfolio.publicUrl}
        </a>
      </motion.aside>
    </div>
  );
}

