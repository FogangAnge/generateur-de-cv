import { useEffect, useMemo, useState } from 'react';
import * as adminService from '../../services/adminService';
import { useUI } from '../../context/UIContext';

export default function RBACPage() {
  const { addToast } = useUI();
  const [roles, setRoles] = useState([]);
  const [permissions, setPermissions] = useState([]);
  const [matrix, setMatrix] = useState({});
  const [selectedRoleId, setSelectedRoleId] = useState('');
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const data = await adminService.getRBACMatrix();
        setRoles(data.roles || []);
        setPermissions(data.permissions || []);
        setMatrix(data.matrix || {});
        const firstRole = data.roles?.[0];
        if (firstRole) setSelectedRoleId(String(firstRole.id));
      } catch {
        addToast({ title: 'Erreur RBAC', message: 'Impossible de charger la matrice RBAC.' });
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [addToast]);

  const selectedPermissionIds = useMemo(() => {
    if (!selectedRoleId) return [];
    return matrix?.[selectedRoleId] || [];
  }, [matrix, selectedRoleId]);

  const togglePermission = (permissionId) => {
    if (!selectedRoleId) return;
    const current = new Set(matrix?.[selectedRoleId] || []);
    if (current.has(permissionId)) current.delete(permissionId);
    else current.add(permissionId);
    setMatrix((prev) => ({ ...prev, [selectedRoleId]: Array.from(current).sort((a, b) => a - b) }));
  };

  const save = async () => {
    if (!selectedRoleId) return;
    setSaving(true);
    try {
      await adminService.updateRolePermissions(selectedRoleId, matrix[selectedRoleId] || []);
      addToast({ title: 'RBAC', message: 'Permissions mises à jour.' });
    } catch {
      addToast({ title: 'Erreur RBAC', message: 'Impossible de sauvegarder la matrice RBAC.' });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-base font-semibold">RBAC Matrix</h2>
        <p className="text-xs text-slate-500 mt-1">
          Assigner des permissions par rôle (super-admin uniquement).
        </p>
      </div>

      {loading ? (
        <div className="text-xs text-slate-400">Chargement…</div>
      ) : (
        <>
          <div className="flex items-center gap-2">
            <label className="text-xs text-slate-600">Rôle :</label>
            <select
              value={selectedRoleId}
              onChange={(e) => setSelectedRoleId(e.target.value)}
              className="text-[11px] rounded-md border border-slate-200 bg-white/70 px-2 py-1"
            >
              {roles.map((r) => (
                <option key={r.id} value={String(r.id)}>
                  {r.name}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={save}
              disabled={saving || !selectedRoleId}
              className="px-3 py-1.5 rounded-md bg-profolio-tealLight/30 text-profolio-tealDark text-[11px] hover:bg-profolio-tealLight/50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {saving ? 'Sauvegarde…' : 'Enregistrer'}
            </button>
          </div>

          <div className="grid md:grid-cols-2 gap-2">
            {permissions.map((p) => {
              const checked = selectedPermissionIds.includes(p.id);
              return (
                <label
                  key={p.id}
                  className="rounded-lg border border-slate-200 bg-white/70 px-3 py-2 flex items-start gap-2 cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => togglePermission(p.id)}
                    className="mt-1"
                  />
                  <span>
                    <span className="block text-xs font-semibold">{p.code}</span>
                    <span className="block text-[11px] text-slate-500">{p.description || '—'}</span>
                  </span>
                </label>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}

