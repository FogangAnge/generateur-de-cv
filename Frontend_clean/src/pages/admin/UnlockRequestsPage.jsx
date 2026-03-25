import { useEffect, useState } from 'react';
import * as adminService from '../../services/adminService';
import { useUI } from '../../context/UIContext';

export default function UnlockRequestsPage() {
  const { addToast } = useUI();
  const [unlockRequests, setUnlockRequests] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const reqs = await adminService.listUnlockRequests();
        setUnlockRequests(reqs || []);
      } catch {
        addToast({
          title: 'Erreur admin',
          message: 'Impossible de charger les demandes de déverrouillage.',
        });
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

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-base font-semibold">Demandes de déverrouillage</h2>
        <p className="text-xs text-slate-500 mt-1">
          Toutes les demandes apparaissent depuis l’endpoint `/admin/unlock-requests`.
        </p>
      </div>

      {loading ? (
        <div className="text-xs text-slate-400">Chargement…</div>
      ) : unlockRequests.length === 0 ? (
        <div className="text-xs text-slate-400">Aucune demande en attente.</div>
      ) : (
        <div className="space-y-2">
          {unlockRequests.map((r) => (
            <div
              key={r.id}
              className="rounded-lg border border-slate-200 bg-white/70 px-3 py-2 flex items-center justify-between gap-3"
            >
              <div className="space-y-0.5">
                <div className="font-medium text-xs">{r.email}</div>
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
    </div>
  );
}

