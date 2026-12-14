import React, { createContext, useContext, useState, useEffect } from 'react';
import { User, AuthResponse } from '../types';
import api from '../services/api';

interface AuthContextType {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isAdmin: boolean;
  isCustomer: boolean;
  loading: boolean;
  login: (authData: AuthResponse) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const fetchAuthenticatedUser = async (authToken: string): Promise<User> => {
  const res = await api.get<User>('/auth/me', {
    headers: { Authorization: `Bearer ${authToken}` },
  });
  return res.data;
};

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('fq_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [token, setToken] = useState<string | null>(() => {
    return localStorage.getItem('fq_token');
  });
  const [loading, setLoading] = useState<boolean>(() => !!localStorage.getItem('fq_token'));

  const logout = () => {
    localStorage.removeItem('fq_token');
    localStorage.removeItem('fq_user');
    setToken(null);
    setUser(null);
    setLoading(false);
  };

  const refreshUser = async () => {
    const savedToken = localStorage.getItem('fq_token');
    if (!savedToken) {
      logout();
      return;
    }

    setLoading(true);
    setToken(savedToken);
    try {
      const currentUser = await fetchAuthenticatedUser(savedToken);
      if (localStorage.getItem('fq_token') !== savedToken) return;
      setUser(currentUser);
      localStorage.setItem('fq_user', JSON.stringify(currentUser));
    } catch {
      if (localStorage.getItem('fq_token') === savedToken) logout();
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const savedToken = localStorage.getItem('fq_token');
    if (!savedToken) return;

    let active = true;
    void fetchAuthenticatedUser(savedToken)
      .then((currentUser) => {
        if (!active || localStorage.getItem('fq_token') !== savedToken) return;
        setUser(currentUser);
        localStorage.setItem('fq_user', JSON.stringify(currentUser));
      })
      .catch(() => {
        if (!active || localStorage.getItem('fq_token') !== savedToken) return;
        localStorage.removeItem('fq_token');
        localStorage.removeItem('fq_user');
        setToken(null);
        setUser(null);
      })
      .finally(() => {
        if (active && localStorage.getItem('fq_token') === savedToken) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const login = async (authData: AuthResponse): Promise<User> => {
    setLoading(true);
    localStorage.setItem('fq_token', authData.access_token);
    setToken(authData.access_token);
    try {
      const currentUser = await fetchAuthenticatedUser(authData.access_token);
      setUser(currentUser);
      localStorage.setItem('fq_user', JSON.stringify(currentUser));
      return currentUser;
    } catch (error) {
      logout();
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const isAdmin = user?.role === 'ADMIN';
  const isCustomer = user?.role === 'CUSTOMER';
  const isAuthenticated = !!token && !!user;

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated,
        isAdmin,
        isCustomer,
        loading,
        login,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
