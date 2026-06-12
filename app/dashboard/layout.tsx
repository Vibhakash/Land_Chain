"use client";

import React, { useState } from "react";
import { useAuth } from "@/hooks/use-auth";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ROLE_TABS, ROLE_DESCRIPTIONS } from "@/lib/constants";
import { UserRole } from "@/lib/types";
import { Menu, X, LogOut, Settings, Wallet } from "lucide-react";
import toast from "react-hot-toast";

interface DashboardLayoutProps {
  children: React.ReactNode;
}

export default function DashboardLayout({ children }: DashboardLayoutProps) {
  const { user, isLoading, isAuthenticated, logout } = useAuth();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  React.useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push("/auth/login");
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading || !isAuthenticated || !user) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  const tabs = ROLE_TABS[user.role];
  const roleColor =
    user.role === UserRole.CITIZEN
      ? "bg-blue-500/20 text-blue-700 dark:text-blue-400 border-blue-500/30"
      : user.role === UserRole.GOVERNMENT
      ? "bg-red-500/20 text-red-700 dark:text-red-400 border-red-500/30"
      : user.role === UserRole.BANK
      ? "bg-green-500/20 text-green-700 dark:text-green-400 border-green-500/30"
      : user.role === UserRole.AUDITOR
      ? "bg-purple-500/20 text-purple-700 dark:text-purple-400 border-purple-500/30"
      : "bg-amber-500/20 text-amber-700 dark:text-amber-400 border-amber-500/30";

  const handleLogout = () => {
    logout();
    toast.success("Logged out successfully");
    router.push("/");
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Mobile Navigation */}
      <div className="lg:hidden sticky top-0 z-40 border-b border-border bg-background/80 backdrop-blur-sm">
        <div className="flex items-center justify-between p-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded bg-primary flex items-center justify-center">
              <span className="text-primary-foreground font-bold text-xs">L</span>
            </div>
            <span className="font-bold text-sm">LandChain</span>
          </div>
          <button onClick={() => setSidebarOpen(!sidebarOpen)}>
            {sidebarOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>

        {sidebarOpen && (
          <div className="border-t border-border p-4 space-y-2">
            {tabs.map((tab) => (
              <Link key={tab.href} href={tab.href}>
                <Button variant="outline" className="w-full justify-start text-sm">
                  {tab.label}
                </Button>
              </Link>
            ))}
            <Button
              variant="destructive"
              className="w-full justify-start text-sm"
              onClick={handleLogout}
            >
              Logout
            </Button>
          </div>
        )}
      </div>

      <div className="flex h-screen">
        {/* Desktop Sidebar */}
        <aside className="hidden lg:flex flex-col w-64 border-r border-border bg-secondary/5">
          {/* Logo */}
          <div className="p-6 border-b border-border flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <span className="text-primary-foreground font-bold">L</span>
            </div>
            <div className="flex-1">
              <div className="font-bold">LandChain</div>
              <div className="text-xs text-muted-foreground">Land Registry</div>
            </div>
          </div>

          {/* User Info */}
          <div className="p-6 border-b border-border">
            <div className="mb-3">
              <div className="font-semibold text-sm">{user.name}</div>
              <div className="text-xs text-muted-foreground truncate">{user.email}</div>
            </div>
            <Badge className={`capitalize w-full justify-center ${roleColor}`}>
              {user.role}
            </Badge>
          </div>

          {/* Navigation Tabs */}
          <nav className="flex-1 overflow-y-auto p-4 space-y-1">
            {tabs.map((tab) => (
              <Link key={tab.href} href={tab.href}>
                <Button
                  variant="ghost"
                  className="w-full justify-start text-sm"
                  asChild
                >
                  <span>{tab.label}</span>
                </Button>
              </Link>
            ))}
          </nav>

          {/* Footer */}
          <div className="p-4 border-t border-border space-y-2">
            <Link href={`/dashboard/${user.role}/wallet-info`}>
              <Button
                variant="outline"
                size="sm"
                className="w-full justify-start gap-2"
              >
                <Wallet size={16} />
                Wallet
              </Button>
            </Link>
            <Button
              variant="outline"
              size="sm"
              className="w-full justify-start gap-2"
              onClick={handleLogout}
            >
              <LogOut size={16} />
              Logout
            </Button>
          </div>
        </aside>

        {/* Main Content */}
        <main className="flex-1 overflow-y-auto">
          {/* Top Navigation Bar */}
          <div className="sticky top-0 z-30 border-b border-border bg-background/80 backdrop-blur-sm px-6 py-4 hidden lg:flex justify-between items-center">
            <div>
              <h1 className="text-xl font-bold capitalize">{user.role} Dashboard</h1>
              <p className="text-sm text-muted-foreground">
                {ROLE_DESCRIPTIONS[user.role]}
              </p>
            </div>
            <div className="flex items-center gap-4">
              <div className="text-right">
                <div className="text-sm font-medium">{user.name}</div>
                <div className="text-xs text-muted-foreground">
                  {user.walletAddress
                    ? `${user.walletAddress.substring(0, 6)}...${user.walletAddress.substring(
                        user.walletAddress.length - 4
                      )}`
                    : "No wallet connected"}
                </div>
              </div>
              <div className="w-10 h-10 rounded-full bg-primary/20 flex items-center justify-center">
                <span className="font-bold text-primary text-sm">
                  {user.name.charAt(0).toUpperCase()}
                </span>
              </div>
            </div>
          </div>

          {/* Page Content */}
          <div className="p-6">{children}</div>
        </main>
      </div>
    </div>
  );
}
