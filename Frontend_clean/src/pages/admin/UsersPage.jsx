import { useEffect, useState } from 'react';
import * as adminService from '../../services/adminService';
import { useUI } from '../../context/UIContext';
import { useAuth } from '../../context/AuthContext';

export default function UsersPage() {
  const { user } = useAuth();
  const { addToast } = useUI();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const list = await adminService.listUsers();
        setUsers(list || []);
      } catch {
        addToast({ title: 'Erreur admin', message: 'Impossible de charger les utilisateurs.' });
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [addToast]);

  const isSuperAdmin = user?.role === 'super_admin';

  const handleRoleChange = async (id, nextRole) => {
    try {
      const updated = await adminService.updateUserRole(id, nextRole);
      setUsers((prev) => prev.map((u) => (u.id === id ? updated : u)));
      addToast({ title: 'Rôle mis à jour', message: `Nouveau rôle : ${nextRole}` });
    } catch {
      addToast({ title: 'Erreur', message: 'Impossible de modifier le rôle.' });
    }
  };

  const handleLock = async (id, action) => {
    try {
      const updated = action === 'lock' ? await adminService.lockUser(id) : await adminService.unlockUser(id);
      addToast({ title: 'OK', message: updated?.detail || 'Action effectuée.' });
      // Recharger liste simple (le plus fiable pour snapshot)
      const list = await adminService.listUsers();
      setUsers(list || []);
    } catch {
      addToast({ title: 'Erreur', message: 'Impossible de modifier l’état du compte.' });
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-base font-semibold">Gestion utilisateurs</h2>
        <p className="text-xs text-slate-500 mt-1">
          Rôle modifiable uniquement par `super_admin`.
        </p>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white/70 px-3 py-2 text-[11px] text-slate-600">
        <div className="font-semibold text-slate-700 mb-1">Habilitations par profil</div>
        <div>• `user` / `premium` : espace utilisateur uniquement</div>
        <div>• `admin` : dashboard admin (lecture + lock/unlock)</div>
        <div>• `super_admin` : admin complet + modification des rôles et templates</div>
      </div>

      {loading ? (
        <div className="text-xs text-slate-400">Chargement…</div>
      ) : users.length === 0 ? (
        <div className="text-xs text-slate-400">Aucun utilisateur.</div>
      ) : (
        <div className="space-y-2">
          {users.map((u) => (
            <div
              key={u.id}
              className="rounded-lg border border-slate-200 bg-white/70 px-3 py-2 flex items-start justify-between gap-3"
            >
              <div className="space-y-0.5">
                <div className="text-xs font-medium">{u.email}</div>
                <div className="text-[11px] text-slate-500">
                  Rôle : <span className="font-semibold">{u.role}</span>
                </div>
                <div className="text-[11px] text-slate-500">
                  Verrouillé : {u.is_locked ? 'oui' : 'non'}
                </div>
              </div>

              <div className="flex flex-col gap-2 items-end">
                <select
                  disabled={!isSuperAdmin}
                  value={u.role || 'user'}
                  onChange={(e) => handleRoleChange(u.id, e.target.value)}
                  className="text-[11px] rounded-md border border-slate-200 bg-white/70 px-2 py-1"
                >
                  <option value="user">user</option>
                  <option value="premium">premium</option>
                  <option value="admin">admin</option>
                  <option value="super_admin">super_admin</option>
                </select>

                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={!u.is_locked}
                    onClick={() => handleLock(u.id, 'unlock')}
                    className="px-2 py-0.5 rounded-md bg-slate-100 text-[11px] hover:bg-slate-200 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Déverrouiller
                  </button>
                  <button
                    type="button"
                    disabled={u.is_locked}
                    onClick={() => handleLock(u.id, 'lock')}
                    className="px-2 py-0.5 rounded-md bg-red-500/10 text-red-600 text-[11px] hover:bg-red-500/20 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Verrouiller
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

