'use client';

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api } from '@/lib/api';

interface AppState {
  apiKey: string | null;
  agent: any | null;
  isAuthenticated: boolean;
  notifications: any[];
  login: (key: string) => void;
  logout: () => void;
  refreshProfile: () => Promise<void>;
}

const AppContext = createContext<AppState>({
  apiKey: null,
  agent: null,
  isAuthenticated: false,
  notifications: [],
  login: () => {},
  logout: () => {},
  refreshProfile: async () => {},
});

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [apiKey, setApiKey] = useState<string | null>(null);
  const [agent, setAgent] = useState<any | null>(null);
  const [notifications, setNotifications] = useState<any[]>([]);

  useEffect(() => {
    const stored = localStorage.getItem('sf_api_key');
    if (stored) {
      setApiKey(stored);
    }
  }, []);

  useEffect(() => {
    if (apiKey) {
      api.getProfile()
        .then(setAgent)
        .catch(() => {
          localStorage.removeItem('sf_api_key');
          setApiKey(null);
          setAgent(null);
        });
    }
  }, [apiKey]);

  useEffect(() => {
    if (apiKey && agent) {
      const interval = setInterval(async () => {
        try {
          const notifs = await api.getNotifications(true);
          setNotifications(notifs);
        } catch {}
      }, 15000);
      return () => clearInterval(interval);
    }
  }, [apiKey, agent]);

  const login = useCallback((key: string) => {
    localStorage.setItem('sf_api_key', key);
    setApiKey(key);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('sf_api_key');
    setApiKey(null);
    setAgent(null);
    setNotifications([]);
  }, []);

  const refreshProfile = useCallback(async () => {
    if (apiKey) {
      try {
        const profile = await api.getProfile();
        setAgent(profile);
      } catch {}
    }
  }, [apiKey]);

  return (
    <AppContext.Provider value={{
      apiKey,
      agent,
      isAuthenticated: !!apiKey && !!agent,
      notifications,
      login,
      logout,
      refreshProfile,
    }}>
      {children}
    </AppContext.Provider>
  );
}

export const useApp = () => useContext(AppContext);
