import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useUI } from '../../context/UIContext';
import * as authService from '../../services/authService';
import { BrandMark } from '../../components/brand/BrandMark';

export default function LoginPage() {
  const { login } = useAuth();
  const { addToast } = useUI();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: '', password: '', role: '' });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [locked, setLocked] = useState(false);

  const handleChange = (e) => {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const loggedUser = await login(form);
      addToast({ title: 'Connexion réussie', message: 'Bienvenue dans Profolio.' });
      const role = loggedUser?.role;
      if (['admin', 'super_admin'].includes(role)) {
        navigate('/admin/dashboard');
      } else {
        navigate('/app');
      }
    } catch (err) {
      // Ici, on peut inspecter err.response.status renvoyé par le backend (ex: 423 Locked).
      if (err?.response?.status === 423) {
        setLocked(true);
        setError('Votre compte est verrouillé. Vous pouvez demander un déverrouillage.');
      } else {
        const data = err?.response?.data;
        const detail = typeof data?.detail === 'string' ? data.detail.toLowerCase() : '';
        if (detail.includes('token') && detail.includes('not valid')) {
          setError("Votre session a expiré ou le token est invalide. Veuillez vous reconnecter.");
        } else if (Array.isArray(data?.role) && data.role.length > 0) {
          setError(`Rôle: ${data.role[0]}`);
        } else if (detail.includes('credentials') && detail.includes('not provided')) {
          setError('Vous devez être connecté pour effectuer cette action.');
        } else if (typeof data === 'string' && data.trim()) {
          setError(data.trim());
        } else {
          setError('Identifiants invalides. Vérifiez votre email et votre mot de passe.');
        }
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleForgot = async () => {
    if (!form.email) {
      setError('Entrez votre email pour recevoir le lien de réinitialisation.');
      return;
    }
    try {
      await authService.requestPasswordReset(form.email);
      addToast({
        title: 'Email envoyé',
        message: "Si un compte existe avec cet email, vous recevrez un lien de réinitialisation."
      });
    } catch (e) {
      setError("Une erreur est survenue lors de l'envoi de l'email.");
    }
  };

  return (
    <div>
      <div className="flex items-center gap-3 mb-3">
        <BrandMark size="sm" />
        <h2 className="text-xl font-semibold">Connexion</h2>
      </div>
      <p className="text-xs text-slate-400 mb-4">Accédez à vos CV et portfolios en un clic.</p>
      <form onSubmit={handleSubmit} className="space-y-3 text-sm">
        <div>
          <label className="block text-xs mb-1 text-slate-300">Email</label>
          <input
            type="email"
            name="email"
            value={form.email}
            onChange={handleChange}
            className="w-full rounded-lg bg-white/70 border border-slate-200 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-500 focus:outline-none focus:ring-1 focus:ring-profolio-tealLight"
          />
        </div>
        <div>
          <label className="block text-xs mb-1 text-slate-300">Rôle (optionnel)</label>
          <select
            name="role"
            value={form.role}
            onChange={handleChange}
            className="w-full rounded-lg bg-white/70 border border-slate-200 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-1 focus:ring-profolio-tealLight"
          >
            <option value="">Auto (selon le compte)</option>
            <option value="user">Utilisateur</option>
            <option value="admin">Admin</option>
            <option value="super_admin">Super-admin</option>
          </select>
        </div>
        <div>
          <div className="flex items-center justify-between">
            <label className="block text-xs mb-1 text-slate-300">Mot de passe</label>
            <button
              type="button"
              onClick={handleForgot}
              className="text-[11px] text-profolio-tealDark hover:text-profolio-teal"
            >
              Mot de passe oublié ?
            </button>
          </div>
          <input
            type="password"
            name="password"
            value={form.password}
            onChange={handleChange}
            className="w-full rounded-lg bg-white/70 border border-slate-200 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-500 focus:outline-none focus:ring-1 focus:ring-profolio-tealLight"
          />
        </div>
        {error && <div className="text-xs text-red-500">{error}</div>}
        {locked && (
          <div className="text-[11px] text-amber-700 bg-amber-500/10 border border-amber-500/30 rounded-md px-3 py-2 mt-1">
            Votre compte semble verrouillé. Un administrateur verra votre demande de déverrouillage dans l’admin
            dashboard.
          </div>
        )}
        <button
          type="submit"
          disabled={submitting}
          className="w-full mt-2 flex justify-center items-center px-4 py-2.5 rounded-lg bg-profolio-tealLight text-slate-950 font-medium text-sm hover:bg-profolio-teal disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
        >
          {submitting ? 'Connexion…' : 'Se connecter'}
        </button>
      </form>
      <p className="mt-4 text-xs text-slate-400">
        Pas encore de compte ?{' '}
        <Link to="/register" className="text-profolio-tealDark hover:text-profolio-teal">
          Créer un compte gratuit
        </Link>
      </p>
    </div>
  );
}

