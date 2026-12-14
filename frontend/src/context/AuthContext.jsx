import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authAPI } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem("skillgap_user");
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem("skillgap_token"));
  const [loading, setLoading] = useState(Boolean(localStorage.getItem("skillgap_token")));

  const refreshUser = useCallback(async () => {
    const activeToken = localStorage.getItem("skillgap_token");
    if (!activeToken) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const { data } = await authAPI.me();
      setUser(data);
      localStorage.setItem("skillgap_user", JSON.stringify(data));
      return data;
    } catch {
      localStorage.removeItem("skillgap_token");
      localStorage.removeItem("skillgap_user");
      setToken(null);
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (token) {
      refreshUser();
    } else {
      setLoading(false);
    }
  }, [token, refreshUser]);

  const setSession = (accessToken, userObj) => {
    localStorage.setItem("skillgap_token", accessToken);
    localStorage.setItem("skillgap_user", JSON.stringify(userObj));
    setToken(accessToken);
    setUser(userObj);
  };

  const login = async (credentials) => {
    const { data } = await authAPI.login(credentials);
    setSession(data.access_token, data.user);
    return data.user;
  };

  const register = async (payload) => {
    const { data } = await authAPI.register(payload);
    setSession(data.access_token, data.user);
    return data.user;
  };

  const logout = async () => {
    try {
      await authAPI.logout();
    } catch {
      // Clear local session regardless of network errors
    } finally {
      localStorage.removeItem("skillgap_token");
      localStorage.removeItem("skillgap_user");
      setToken(null);
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(user && token),
        isAdmin: user?.role === "admin",
        login,
        register,
        logout,
        refreshUser,
        setUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
