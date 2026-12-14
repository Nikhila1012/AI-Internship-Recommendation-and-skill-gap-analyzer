import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import type { User, RegisterPayload, LoginPayload } from '../api/auth';
import {
  registerUser,
  loginUser,
  getCurrentUser,
  logoutUser as apiLogout
} from '../api/auth';

interface AuthContextType {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  profileCompleted: boolean;
  loading: boolean;
  error: string | null;
  login: (credentials: LoginPayload) => Promise<User>;
  register: (payload: RegisterPayload) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  updateProfileCompletedState: (status: boolean) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // Clear any legacy localStorage persistent auth data to enforce session-only auth
  useEffect(() => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  }, []);

  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem('token'));
  const [user, setUser] = useState<User | null>(() => {
    const saved = sessionStorage.getItem('user');
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch {
        return null;
      }
    }
    return null;
  });
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const updateProfileCompletedState = useCallback((status: boolean) => {
    setUser((prevUser) => {
      if (!prevUser) return null;
      if (prevUser.profile_completed === status) return prevUser;
      const updatedUser = { ...prevUser, profile_completed: status };
      sessionStorage.setItem('user', JSON.stringify(updatedUser));
      return updatedUser;
    });
  }, []);

  const logout = useCallback(() => {
    sessionStorage.removeItem('token');
    sessionStorage.removeItem('user');
    sessionStorage.removeItem('activeProfileId');
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    localStorage.removeItem('activeProfileId');
    setToken(null);
    setUser(null);
    apiLogout().catch(() => {});
  }, []);

  const refreshUser = useCallback(async () => {
    const storedToken = sessionStorage.getItem('token');
    if (!storedToken) {
      setLoading(false);
      return;
    }
    try {
      const res = await getCurrentUser();
      setUser((prevUser) => {
        if (prevUser && JSON.stringify(prevUser) === JSON.stringify(res.user)) {
          return prevUser;
        }
        sessionStorage.setItem('user', JSON.stringify(res.user));
        return res.user;
      });
    } catch (err: any) {
      console.warn('Session restoration failed:', err.message);
      logout();
    } finally {
      setLoading(false);
    }
  }, [logout]);

  useEffect(() => {
    refreshUser();

    const handleUnauthorized = () => {
      logout();
    };

    window.addEventListener('auth-unauthorized', handleUnauthorized);
    return () => {
      window.removeEventListener('auth-unauthorized', handleUnauthorized);
    };
  }, [refreshUser, logout]);

  const login = async (credentials: LoginPayload): Promise<User> => {
    setLoading(true);
    setError(null);
    try {
      const res = await loginUser(credentials);
      setToken(res.access_token);
      setUser(res.user);
      sessionStorage.setItem('token', res.access_token);
      sessionStorage.setItem('user', JSON.stringify(res.user));
      return res.user;
    } catch (err: any) {
      setError(err.message || 'Login failed');
      throw err;
    } finally {
      setLoading(false);
    }
  };

  const register = async (payload: RegisterPayload): Promise<User> => {
    setLoading(true);
    setError(null);
    try {
      const res = await registerUser(payload);
      setToken(res.access_token);
      setUser(res.user);
      sessionStorage.setItem('token', res.access_token);
      sessionStorage.setItem('user', JSON.stringify(res.user));
      return res.user;
    } catch (err: any) {
      setError(err.message || 'Registration failed');
      throw err;
    } finally {
      setLoading(false);
    }
  };

  const isAuthenticated = !!token && !!user;
  const profileCompleted = !!user?.profile_completed;

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated,
        profileCompleted,
        loading,
        error,
        login,
        register,
        logout,
        refreshUser,
        updateProfileCompletedState,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
