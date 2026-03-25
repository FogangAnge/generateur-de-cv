import { useEffect, useMemo, useState } from 'react';
import * as adminService from '../../services/adminService';
import { useUI } from '../../context/UIContext';

export default function AuditLogsPage() {
  const { addToast } = useUI();
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  const [eventType, setEventType] = useState('');
  const [targetUserId, setTargetUserId] = useState('');

  const canSearch = useMemo(() => true, []);

  const load = async () => {
    setLoading(true);
    try {
      const data = await adminService.listAuditLogs({
        event_type: eventType || undefined,
        target_user_id: targetUserId || undefined
      });
      setLogs(data || []);
    } catch {
      addToast({ title: 'Erreur admin', message: 'Impossible de charger les audits.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    load();
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-base font-semibold">Audit logs</h2>
        <p className="text-xs text-slate-500 mt-1">
          Filtrage optionnel par `event_type` ou `target_user_id`.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-3 gap-2">
        <input
          type="text"
          value={eventType}
          onChange={(e) => setEventType(e.target.value)}
          placeholder="event_type (ex: cv.created)"
          className="text-[11px] rounded-md border border-slate-200 bg-white/70 px-2 py-1"
        />
        <input
          type="text"
          value={targetUserId}
          onChange={(e) => setTargetUserId(e.target.value)}
          placeholder="target_user_id"
          className="text-[11px] rounded-md border border-slate-200 bg-white/70 px-2 py-1"
        />
        <button
          type="submit"
          disabled={!canSearch || loading}
          className="px-3 py-2 rounded-md bg-profolio-tealLight/30 text-profolio-tealDark text-[11px] hover:bg-profolio-tealLight/50 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? 'Chargement…' : 'Rechercher'}
        </button>
      </form>

      <div className="flex flex-wrap gap-2 text-[11px]">
        <button
          type="button"
          onClick={() => {
            setEventType('auth.login');
            setTargetUserId('');
            setTimeout(load, 0);
          }}
          className="px-2 py-1 rounded-md bg-slate-100 hover:bg-slate-200"
        >
          Connexions
        </button>
        <button
          type="button"
          onClick={() => {
            setEventType('auth.logout');
            setTargetUserId('');
            setTimeout(load, 0);
          }}
          className="px-2 py-1 rounded-md bg-slate-100 hover:bg-slate-200"
        >
          Déconnexions
        </button>
        <button
          type="button"
          onClick={() => {
            setEventType('');
            setTargetUserId('');
            setTimeout(load, 0);
          }}
          className="px-2 py-1 rounded-md bg-slate-100 hover:bg-slate-200"
        >
          Tous les audits
        </button>
      </div>

      {loading ? (
        <div className="text-xs text-slate-400">Chargement…</div>
      ) : logs.length === 0 ? (
        <div className="text-xs text-slate-400">Aucun audit trouvé.</div>
      ) : (
        <div className="space-y-2">
          {logs.slice(0, 50).map((l) => (
            <div key={l.id} className="rounded-lg border border-slate-200 bg-white/70 px-3 py-2">
              <div className="text-xs font-semibold">{l.event_type}</div>
              <div className="text-[11px] text-slate-500">
                Date/heure : {l.created_at ? new Date(l.created_at).toLocaleString() : '—'}
              </div>
              <div className="text-[11px] text-slate-600">
                Action : {l.action || '—'} • ID : {l.target_id || '—'} • Path : {l.path || '—'}
              </div>
              <div className="text-[11px] text-slate-500 mt-1">
                Acteur : {l.actor?.email || '—'} • Cible : {l.target_user?.email || '—'}
              </div>
            </div>
          ))}
          <div className="text-[11px] text-slate-400">Affichage : 50 derniers résultats.</div>
        </div>
      )}
    </div>
  );
}

