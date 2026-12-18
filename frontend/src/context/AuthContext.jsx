import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const applyTheme = useCallback((theme) => {
    const html = document.documentElement;
    if (theme === 'light') {
      html.classList.remove('dark');
      html.classList.add('light');
    } else {
      html.classList.remove('light');
      html.classList.add('dark');
    }
  }, []);

  const refreshUser = useCallback(async () => {
    const token = getToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const me = await api.me();
      setUser(me);
      applyTheme(me.preferred_theme);
      return me;
    } catch {
      setToken(null);
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, [applyTheme]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email, password) => {
    const res = await api.login({ email, password });
    setToken(res.access_token);
    setUser(res.user);
    applyTheme(res.user.preferred_theme);
    return res.user;
  };

  const register = async (fullName, email, password) => {
    const res = await api.register({ full_name: fullName, email, password });
    setToken(res.access_token);
    setUser(res.user);
    applyTheme(res.user.preferred_theme);
    return res.user;
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    applyTheme('dark');
  };

  const updatePreferences = async (payload) => {
    const updated = await api.updatePreferences(payload);
    setUser(updated);
    applyTheme(updated.preferred_theme);
    return updated;
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, refreshUser, updatePreferences }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
