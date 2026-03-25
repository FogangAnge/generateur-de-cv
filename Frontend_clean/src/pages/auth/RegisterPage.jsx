import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useUI } from '../../context/UIContext';
import { BrandMark } from '../../components/brand/BrandMark';

export default function RegisterPage() {
  const { register } = useAuth();
  const { addToast } = useUI();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    fullName: '',
    email: '',
    password: '',
    requested_role: 'user',
    invite_code: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const createdUser = await register(form);
      addToast({ title: 'Compte créé', message: 'Votre espace Profolio est prêt.' });
      const role = createdUser?.role;
      if (['admin', 'super_admin'].includes(role)) {
        navigate('/admin/dashboard');
      } else {
        navigate('/app');
      }
    } catch (err) {
      const data = err?.response?.data;
      if (!err?.response) {
        setError(
          "Impossible de contacter le backend. Vérifie que l'API Django tourne sur http://127.0.0.1:8000."
        );
        return;
      }

      // Normalise: le backend DRF peut renvoyer soit un string, soit un objet (ex: {email: [...]}).
      if (typeof data === 'string' && data.trim()) {
        setError(data.trim());
      } else if (data?.detail && typeof data.detail === 'string') {
        const detail = data.detail;
        const lower = detail.toLowerCase();
        if (lower.includes("token") && lower.includes("not valid")) {
          setError("Votre session a expiré ou le token est invalide. Veuillez vous reconnecter.");
        } else if (lower.includes("credentials") && lower.includes("not provided")) {
          setError("Vous devez être connecté pour effectuer cette action.");
        } else {
          setError(detail);
        }
      } else if (Array.isArray(data?.non_field_errors) && data.non_field_errors.length > 0) {
        setError(data.non_field_errors[0]);
      } else if (Array.isArray(data?.email) && data.email.length > 0) {
        setError(`Email: ${data.email[0]}`);
      } else if (Array.isArray(data?.password) && data.password.length > 0) {
        setError(`Mot de passe: ${data.password[0]}`);
      } else if (Array.isArray(data?.password_confirm) && data.password_confirm.length > 0) {
        setError(`Confirmation: ${data.password_confirm[0]}`);
      } else if (Array.isArray(data?.requested_role) && data.requested_role.length > 0) {
        setError(`Rôle: ${data.requested_role[0]}`);
      } else if (Array.isArray(data?.invite_code) && data.invite_code.length > 0) {
        setError(`Code d'invitation: ${data.invite_code[0]}`);
      } else {
        setError("Impossible de créer le compte. Vérifie les champs saisis.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div className="flex items-center gap-3 mb-3">
        <BrandMark size="sm" />
        <h2 className="text-xl font-semibold mb-0">Créer un compte</h2>
      </div>
      <p className="text-xs text-slate-400 mb-4">Gratuit pour commencer. Aucun moyen de paiement requis.</p>
      <form onSubmit={handleSubmit} className="space-y-3 text-sm">
        <div>
          <label className="block text-xs mb-1 text-slate-300">Nom complet</label>
          <input
            type="text"
            name="fullName"
            value={form.fullName}
            onChange={handleChange}
            className="w-full rounded-lg bg-white/70 border border-slate-200 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-500 focus:outline-none focus:ring-1 focus:ring-profolio-tealLight"
          />
        </div>
        <div>
          <label className="block text-xs mb-1 text-slate-300">Email professionnel</label>
          <input
            type="email"
            name="email"
            value={form.email}
            onChange={handleChange}
            className="w-full rounded-lg bg-white/70 border border-slate-200 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-500 focus:outline-none focus:ring-1 focus:ring-profolio-tealLight"
          />
        </div>
        <div>
          <label className="block text-xs mb-1 text-slate-300">Mot de passe</label>
          <input
            type="password"
            name="password"
            value={form.password}
            onChange={handleChange}
            className="w-full rounded-lg bg-white/70 border border-slate-200 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-500 focus:outline-none focus:ring-1 focus:ring-profolio-tealLight"
          />
        </div>
        <div>
          <label className="block text-xs mb-1 text-slate-300">Rôle (optionnel)</label>
          <select
            name="requested_role"
            value={form.requested_role}
            onChange={handleChange}
            className="w-full rounded-lg bg-white/70 border border-slate-200 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-1 focus:ring-profolio-tealLight"
          >
            <option value="user">Utilisateur</option>
            <option value="admin">Admin</option>
            <option value="super_admin">Super-admin</option>
          </select>
        </div>
        {form.requested_role !== 'user' && (
          <div>
            <label className="block text-xs mb-1 text-slate-300">Code d'invitation</label>
            <input
              type="text"
              name="invite_code"
              value={form.invite_code}
              onChange={handleChange}
              placeholder="Entrez votre code admin/super-admin"
              className="w-full rounded-lg bg-white/70 border border-slate-200 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-500 focus:outline-none focus:ring-1 focus:ring-profolio-tealLight"
            />
          </div>
        )}
        {error && <div className="text-xs text-red-500">{error}</div>}
        <button
          type="submit"
          disabled={submitting}
          className="w-full mt-2 flex justify-center items-center px-4 py-2.5 rounded-lg bg-profolio-tealLight text-slate-950 font-medium text-sm hover:bg-profolio-teal disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
        >
          {submitting ? 'Création du compte…' : 'Créer mon compte'}
        </button>
      </form>
      <p className="mt-4 text-xs text-slate-400">
        Déjà inscrit ?{' '}
        <Link to="/login" className="text-profolio-tealDark hover:text-profolio-teal">
          Se connecter
        </Link>
      </p>
    </div>
  );
}

