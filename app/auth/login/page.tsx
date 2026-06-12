"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { apiClient } from "@/lib/api-client";
import { STORAGE_KEYS, DEMO_MODE } from "@/lib/constants";
import { DEMO_CITIZENS, DEMO_GOVERNMENT, DEMO_BANK, DEMO_AUDITOR, DEMO_ADMIN } from "@/lib/demo-data";
import toast from "react-hot-toast";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [demoExpanded, setDemoExpanded] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      const response = await apiClient.post("/api/auth/login", {
        email,
        password,
      });

      if (response.data.success) {
        const { user, token } = response.data.data;
        localStorage.setItem(STORAGE_KEYS.AUTH_TOKEN, token);
        localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(user));
        toast.success(`Welcome back, ${user.name}!`);
        router.push("/dashboard");
      } else {
        toast.error(response.data.error || "Login failed");
      }
    } catch (error: any) {
      toast.error(error.response?.data?.error || "An error occurred during login");
    } finally {
      setIsLoading(false);
    }
  };

  const handleDemoLogin = (demoUser: any) => {
    localStorage.setItem(STORAGE_KEYS.AUTH_TOKEN, "demo-token-" + demoUser.id);
    localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(demoUser));
    localStorage.setItem(STORAGE_KEYS.DEMO_MODE, "true");
    toast.success(`Demo mode: Logged in as ${demoUser.name}`);
    router.push("/dashboard");
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-background to-secondary/10 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="flex items-center justify-center gap-2 mb-8">
          <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
            <span className="text-primary-foreground font-bold">L</span>
          </div>
          <span className="font-bold text-xl">LandChain</span>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Sign In</CardTitle>
            <CardDescription>
              Enter your credentials to access your account
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="text-sm font-medium mb-2 block">Email</label>
                <Input
                  type="email"
                  placeholder="your@email.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>
              <div>
                <label className="text-sm font-medium mb-2 block">Password</label>
                <Input
                  type="password"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
              </div>
              <Button
                type="submit"
                className="w-full"
                disabled={isLoading}
              >
                {isLoading ? "Signing in..." : "Sign In"}
              </Button>
            </form>

            {DEMO_MODE && (
              <div className="mt-6 pt-6 border-t">
                <button
                  onClick={() => setDemoExpanded(!demoExpanded)}
                  className="w-full text-center text-sm text-muted-foreground hover:text-foreground transition"
                >
                  {demoExpanded ? "Hide" : "Show"} Demo Accounts
                </button>

                {demoExpanded && (
                  <div className="mt-4 space-y-2">
                    <p className="text-xs text-muted-foreground mb-3">
                      Emergency Demo Mode: Click any role to enter
                    </p>
                    <div className="grid grid-cols-2 gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleDemoLogin(DEMO_CITIZENS[0])}
                      >
                        Citizen
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleDemoLogin(DEMO_GOVERNMENT)}
                      >
                        Government
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleDemoLogin(DEMO_BANK)}
                      >
                        Bank
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleDemoLogin(DEMO_AUDITOR)}
                      >
                        Auditor
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleDemoLogin(DEMO_ADMIN)}
                        className="col-span-2"
                      >
                        Admin
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            )}

            <div className="mt-6 text-center text-sm">
              <span className="text-muted-foreground">Don&apos;t have an account? </span>
              <Link
                href="/auth/register"
                className="text-primary font-medium hover:underline"
              >
                Sign up
              </Link>
            </div>
          </CardContent>
        </Card>

        {/* Info Cards */}
        <div className="mt-6 space-y-3">
          <div className="bg-secondary/20 border border-border rounded-lg p-4">
            <p className="text-sm text-muted-foreground">
              <span className="font-medium text-foreground">Demo Mode:</span> Use demo accounts to explore the platform without a backend connection.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
