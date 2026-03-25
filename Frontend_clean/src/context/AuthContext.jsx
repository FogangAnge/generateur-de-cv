import { createContext, useContext, useEffect, useState } from 'react';
import * as authService from '../services/authService';

// Contexte d'authentification.
// Le backend reste la source de vérité, le frontend garde seulement un snapshot (token + profil).

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const storedToken = window.localStorage.getItem('profolio_token');
    if (!storedToken) {
      setLoading(false);
      return;
    }
    setToken(storedToken);
    authService
      .getCurrentUser(storedToken)
      .then((me) => setUser(me))
      .catch(() => {
        // Token invalide/expiré : on supprime pour éviter des redirections fantômes.
        window.localStorage.removeItem('profolio_token');
        setToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (credentials) => {
    const { token: newToken, user: loggedUser } = await authService.login(credentials);
    setToken(newToken);
    setUser(loggedUser);
    window.localStorage.setItem('profolio_token', newToken);
    return loggedUser;
  };

  const register = async (payload) => {
    const { token: newToken, user: createdUser } = await authService.register(payload);
    setToken(newToken);
    setUser(createdUser);
    window.localStorage.setItem('profolio_token', newToken);
    return createdUser;
  };

  const logout = () => {
    // Best effort: journaliser la déconnexion côté backend pour audit.
    authService.logout().catch(() => {});
    setToken(null);
    setUser(null);
    window.localStorage.removeItem('profolio_token');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(user && token),
        login,
        register,
        logout
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth doit être utilisé dans un AuthProvider');
  }
  return ctx;
}

