import React, { createContext, useContext, useState, useEffect, useRef, useCallback } from 'react';
import api from '../services/api';

const AuthContext = createContext(null);

const loadStoredUser = () => {
  try {
    const saved = localStorage.getItem('pharmacare_user');
    return saved ? JSON.parse(saved) : null;
  } catch {
    localStorage.removeItem('pharmacare_user');
    return null;
  }
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(loadStoredUser);
  const [token, setToken] = useState(() => localStorage.getItem('pharmacare_token'));
  const [isLoading, setIsLoading] = useState(true);
  const skipNextVerifyRef = useRef(false);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('pharmacare_token');
    localStorage.removeItem('pharmacare_user');
  }, []);

  useEffect(() => {
    const handleUnauthorized = () => logout();
    window.addEventListener('pharmacare:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('pharmacare:unauthorized', handleUnauthorized);
  }, [logout]);

  useEffect(() => {
    let ignore = false;
    const verifyUser = async () => {
      if (skipNextVerifyRef.current) {
        skipNextVerifyRef.current = false;
        setIsLoading(false);
        return;
      }
      if (token) {
        try {
          const res = await api.get('/auth/profile');
          if (!ignore && res.data?.success) {
            setUser(res.data.user);
            localStorage.setItem('pharmacare_user', JSON.stringify(res.data.user));
          }
        } catch (err) {
          console.error('[Auth Verify Failed]:', err.message);
          if (!ignore && (err.response?.status === 401 || err.response?.status === 403)) {
            logout();
          }
        }
      }
      if (!ignore) setIsLoading(false);
    };
    verifyUser();
    return () => {
      ignore = true;
    };
  }, [token, logout]);

  const login = async (email, password) => {
    const res = await api.post('/auth/login', { email, password });
    if (res.data?.success) {
      const { token: newToken, user: userData } = res.data;
      skipNextVerifyRef.current = true;
      setToken(newToken);
      setUser(userData);
      localStorage.setItem('pharmacare_token', newToken);
      localStorage.setItem('pharmacare_user', JSON.stringify(userData));
      return userData;
    }
    throw new Error(res.data?.message || 'Login failed');
  };

  const register = async (userData) => {
    const res = await api.post('/auth/register', userData);
    if (res.data?.success) {
      const { token: newToken, user: newUser } = res.data;
      skipNextVerifyRef.current = true;
      setToken(newToken);
      setUser(newUser);
      localStorage.setItem('pharmacare_token', newToken);
      localStorage.setItem('pharmacare_user', JSON.stringify(newUser));
      return newUser;
    }
    throw new Error(res.data?.message || 'Registration failed');
  };

  // Quick 1-click login for assessment evaluators (Indian Credentials)
  const quickLogin = async (role) => {
    const credentials = {
      admin: { email: 'admin@pharmacare.in', password: 'Admin@123' },
      staff: { email: 'staff@pharmacare.in', password: 'Staff@123' },
      customer: { email: 'customer@pharmacare.in', password: 'Customer@123' },
    };
    const target = credentials[role];
    if (target) {
      return login(target.email, target.password);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        role: user?.role || 'guest',
        isAuthenticated: Boolean(user && token),
        isLoading,
        login,
        register,
        logout,
        quickLogin,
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
