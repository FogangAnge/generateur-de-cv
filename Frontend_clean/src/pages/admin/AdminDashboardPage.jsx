import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid
} from 'recharts';
import * as adminService from '../../services/adminService';
import { useUI } from '../../context/UIContext';
import { BrandMark } from '../../components/brand/BrandMark';

// Dashboard admin avec graphiques animés et gestion des comptes/templates.

export default function AdminDashboardPage() {
  const [overview, setOverview] = useState(null);
  const [unlockRequests, setUnlockRequests] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);
  const { addToast } = useUI();

  useEffect(() => {
    const load = async () => {
      try {
        const [ov, unlocks, tpl] = await Promise.all([
          adminService.getAdminOverview(),
          adminService.listUnlockRequests(),
          adminService.listTemplates()
        ]);
        setOverview(ov);
        setUnlockRequests(unlocks || []);
        setTemplates(tpl || []);
      } catch (e) {
        addToast({ title: 'Erreur admin', message: 'Impossible de charger les données admin.' });
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [addToast]);

  const handleResolveUnlock = async (id, action) => {
    try {
      await adminService.resolveUnlockRequest(id, action);
      setUnlockRequests((prev) => prev.filter((r) => r.id !== id));
      addToast({ title: 'Demande traitée', message: `Action : ${action}` });
    } catch {
      addToast({ title: 'Erreur', message: 'Impossible de traiter la demande.' });
    }
  };

  const toggleTemplatePremium = async (template) => {
    try {
      const updated = await adminService.updateTemplatePermissions(template.id, {
        isPremium: !template.isPremium
      });
      setTemplates((prev) => prev.map((t) => (t.id === template.id ? updated : t)));
      addToast({
        title: 'Template mis à jour',
        message: `Statut premium : ${updated.isPremium ? 'activé' : 'désactivé'}.`
      });
    } catch {
      addToast({ title: 'Erreur', message: 'Impossible de mettre à jour le template.' });
    }
  };

  if (loading || !overview) {
    return <div className="text-xs text-slate-400">Chargement du dashboard admin…</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <BrandMark size="sm" />
            <h1 className="text-xl font-semibold">Vue globale</h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Suivi des utilisateurs, CV, portfolios et micro‑paiements. Toutes les données viennent des endpoints
            `/admin/*`.
          </p>
        </div>
      </div>

      <div className="grid sm:grid-cols-3 gap-4 text-xs">
        <div className="glass-panel p-3">
          <div className="text-slate-400">Utilisateurs</div>
          <div className="text-2xl font-semibold mt-1">{overview.usersCount}</div>
        </div>
        <div className="glass-panel p-3">
          <div className="text-slate-400">CV / Portfolios</div>
          <div className="text-2xl font-semibold mt-1">
            {overview.cvsCount} / {overview.portfoliosCount}
          </div>
        </div>
        <div className="glass-panel p-3">
          <div className="text-slate-400">MRR</div>
          <div className="text-2xl font-semibold mt-1">{overview.mrr}€</div>
        </div>
      </div>

      <div className="grid lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)] gap-5">
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-panel p-4 h-64"
        >
          <div className="text-xs text-slate-400 mb-2">Nouvelle création de CV par jour</div>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={overview.charts?.cvsPerDay || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="date" stroke="#64748b" fontSize={10} />
              <YAxis stroke="#64748b" fontSize={10} />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'rgba(255,255,255,0.92)',
                  border: '1px solid rgba(148,163,184,0.35)',
                  fontSize: 11
                }}
              />
              <Line type="monotone" dataKey="count" stroke="#3DD68C" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.05 }}
          className="glass-panel p-4 h-64"
        >
          <div className="text-xs text-slate-400 mb-2">Revenus par plan</div>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={overview.charts?.revenueByPlan || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="plan" stroke="#64748b" fontSize={10} />
              <YAxis stroke="#64748b" fontSize={10} />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'rgba(255,255,255,0.92)',
                  border: '1px solid rgba(148,163,184,0.35)',
                  fontSize: 11
                }}
              />
              <Bar dataKey="amount" fill="#7C3AED" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </motion.div>
      </div>

      <div className="grid md:grid-cols-2 gap-5 text-xs">
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-panel p-4 space-y-3"
        >
          <div className="flex items-center justify-between">
            <span className="font-medium">Demandes de déverrouillage</span>
            <span className="text-[11px] text-slate-500">{unlockRequests.length} en attente</span>
          </div>
          {unlockRequests.length === 0 ? (
            <div className="text-[11px] text-slate-500">
              Aucune demande en attente. Les statuts viennent de `/admin/account-unlock-requests`.
            </div>
          ) : (
            <div className="space-y-2">
              {unlockRequests.map((r) => (
                <div
                  key={r.id}
                  className="rounded-lg border border-slate-200 bg-white/70 px-3 py-2 flex items-center justify-between gap-3"
                >
                  <div className="space-y-0.5">
                    <div className="font-medium">{r.email}</div>
                    <div className="text-[11px] text-slate-500">Motif : {r.reason}</div>
                  </div>
                  <div className="flex flex-col gap-1">
                    <button
                      onClick={() => handleResolveUnlock(r.id, 'approve')}
                      className="px-2 py-0.5 rounded-md bg-profolio-green/15 text-profolio-green text-[11px] hover:bg-profolio-green/25"
                    >
                      Déverrouiller
                    </button>
                    <button
                      onClick={() => handleResolveUnlock(r.id, 'reject')}
                      className="px-2 py-0.5 rounded-md bg-red-500/10 text-red-600 text-[11px] hover:bg-red-500/20"
                    >
                      Refuser
                    </button>
                  </div>
                </div>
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
          <div className="flex items-center justify-between">
            <span className="font-medium">Templates & permissions</span>
          </div>
          {templates.length === 0 ? (
            <div className="text-[11px] text-slate-500">
              Aucun template défini. Créez-les côté backend et exposez-les sur `/admin/templates`.
            </div>
          ) : (
            <div className="space-y-2">
              {templates.map((tpl) => (
                <div
                  key={tpl.id}
                  className="rounded-lg border border-slate-200 bg-white/70 px-3 py-2 flex items-center justify-between gap-3"
                >
                  <div className="space-y-0.5">
                    <div className="font-medium">{tpl.name}</div>
                    <div className="text-[11px] text-slate-500">
                      Clé : {tpl.key} • Type : {tpl.isPremium ? 'Premium' : 'Gratuit'}
                    </div>
                  </div>
                  <button
                    onClick={() => toggleTemplatePremium(tpl)}
                    className="px-2 py-1 rounded-md bg-slate-100 text-[11px] hover:bg-slate-200"
                  >
                    {tpl.isPremium ? 'Rendre gratuit' : 'Rendre premium'}
                  </button>
                </div>
              ))}
            </div>
          )}
        </motion.div>
      </div>
    </div>
  );
}

