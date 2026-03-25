import { useEffect, useState } from 'react';
import * as adminService from '../../services/adminService';
import { useUI } from '../../context/UIContext';

export default function TemplatesPage() {
  const { addToast } = useUI();
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    name: '',
    category: 'cv',
    isPremium: false,
    previewImageFile: null,
    templateFile: null
  });

  useEffect(() => {
    const load = async () => {
      try {
        const tpl = await adminService.listTemplates();
        setTemplates(tpl || []);
      } catch {
        addToast({ title: 'Erreur admin', message: 'Impossible de charger les templates.' });
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [addToast]);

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

  const handleCreate = async (e) => {
    e.preventDefault();
    setCreating(true);
    try {
      const created = await adminService.createTemplate(form);
      setTemplates((prev) => [created, ...prev]);
      setForm({
        name: '',
        category: 'cv',
        isPremium: false,
        previewImageFile: null,
        templateFile: null
      });
      addToast({ title: 'Template créé', message: 'Le template a été uploadé.' });
    } catch {
      addToast({ title: 'Erreur', message: "Impossible de créer le template (permission/admin)." });
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-base font-semibold">Templates & habilitations</h2>
        <p className="text-xs text-slate-500 mt-1">Upload et gestion via `/admin/templates/` (admin/super-admin).</p>
      </div>

      <form onSubmit={handleCreate} className="rounded-lg border border-slate-200 bg-white/70 p-3 grid md:grid-cols-5 gap-2 items-end">
        <input
          type="text"
          placeholder="Nom du template"
          value={form.name}
          onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))}
          className="text-[11px] rounded-md border border-slate-200 bg-white/70 px-2 py-1"
          required
        />
        <select
          value={form.category}
          onChange={(e) => setForm((p) => ({ ...p, category: e.target.value }))}
          className="text-[11px] rounded-md border border-slate-200 bg-white/70 px-2 py-1"
        >
          <option value="cv">cv</option>
          <option value="portfolio">portfolio</option>
        </select>
        <label className="text-[11px] flex items-center gap-2">
          <input
            type="checkbox"
            checked={form.isPremium}
            onChange={(e) => setForm((p) => ({ ...p, isPremium: e.target.checked }))}
          />
          Premium
        </label>
        <input
          type="file"
          accept="image/*"
          onChange={(e) => setForm((p) => ({ ...p, previewImageFile: e.target.files?.[0] || null }))}
          className="text-[11px]"
        />
        <input
          type="file"
          onChange={(e) => setForm((p) => ({ ...p, templateFile: e.target.files?.[0] || null }))}
          className="text-[11px]"
        />
        <button
          type="submit"
          disabled={creating}
          className="md:col-span-5 px-3 py-2 rounded-md bg-profolio-tealLight/30 text-profolio-tealDark text-[11px] hover:bg-profolio-tealLight/50 disabled:opacity-50"
        >
          {creating ? 'Upload…' : 'Créer / uploader le template'}
        </button>
      </form>

      {loading ? (
        <div className="text-xs text-slate-400">Chargement…</div>
      ) : templates.length === 0 ? (
        <div className="text-xs text-slate-400">Aucun template trouvé.</div>
      ) : (
        <div className="space-y-2">
          {templates.map((tpl) => (
            <div
              key={tpl.id}
              className="rounded-lg border border-slate-200 bg-white/70 px-3 py-2 flex items-center justify-between gap-3"
            >
              <div className="space-y-0.5">
                <div className="font-medium text-sm">{tpl.name}</div>
                <div className="text-[11px] text-slate-500">
                  Clé : {tpl.key} • Type : {tpl.isPremium ? 'Premium' : 'Gratuit'}
                </div>
                {tpl.previewImage ? (
                  <img src={tpl.previewImage} alt={tpl.name} className="mt-2 h-12 w-20 object-cover rounded border border-slate-200" />
                ) : null}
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
    </div>
  );
}

