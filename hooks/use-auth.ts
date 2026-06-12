"use client";

import { useCallback, useEffect, useState } from "react";
import { User, UserRole } from "@/lib/types";
import { STORAGE_KEYS } from "@/lib/constants";

interface AuthState {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

export function useAuth() {
  const [auth, setAuth] = useState<AuthState>({
    user: null,
    token: null,
    isLoading: true,
    isAuthenticated: false,
  });

  // Initialize from localStorage
  useEffect(() => {
    const token = localStorage.getItem(STORAGE_KEYS.AUTH_TOKEN);
    const userStr = localStorage.getItem(STORAGE_KEYS.USER);

    if (token && userStr) {
      try {
        const user = JSON.parse(userStr);
        setAuth({
          user,
          token,
          isLoading: false,
          isAuthenticated: true,
        });
      } catch (e) {
        console.error("Failed to parse user from storage", e);
        setAuth((prev) => ({ ...prev, isLoading: false }));
      }
    } else {
      setAuth((prev) => ({ ...prev, isLoading: false }));
    }
  }, []);

  const setUser = useCallback((user: User | null, token?: string) => {
    if (user && token) {
      localStorage.setItem(STORAGE_KEYS.AUTH_TOKEN, token);
      localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(user));
      setAuth({
        user,
        token,
        isLoading: false,
        isAuthenticated: true,
      });
    } else {
      localStorage.removeItem(STORAGE_KEYS.AUTH_TOKEN);
      localStorage.removeItem(STORAGE_KEYS.USER);
      localStorage.removeItem(STORAGE_KEYS.REFRESH_TOKEN);
      setAuth({
        user: null,
        token: null,
        isLoading: false,
        isAuthenticated: false,
      });
    }
  }, []);

  const logout = useCallback(() => {
    setUser(null);
  }, [setUser]);

  return {
    ...auth,
    setUser,
    logout,
  };
}

export function useRole() {
  const { user } = useAuth();
  return user?.role as UserRole | undefined;
}

export function useHasPermission() {
  const { user } = useAuth();

  return useCallback(
    (permission: string): boolean => {
      if (!user) return false;
      if (user.role === UserRole.ADMIN) return true;

      // This would be expanded based on your permissions system
      return true;
    },
    [user]
  );
}
