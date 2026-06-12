"use client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { DEMO_STATS, DEMO_AUDIT_LOGS } from "@/lib/demo-data";
import { formatDate } from "@/lib/utils";
import { Users, Settings, BarChart3, Activity } from "lucide-react";

export default function AdminDashboard() {
  const stats = [
    { label: "Total Users", value: DEMO_STATS.totalUsers, icon: Users, color: "bg-blue-500/20" },
    { label: "Active Users", value: DEMO_STATS.activeUsers, icon: Activity, color: "bg-green-500/20" },
    { label: "Total Records", value: DEMO_STATS.totalLands, icon: BarChart3, color: "bg-purple-500/20" },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold mb-2">System Administration</h1>
        <p className="text-muted-foreground">Manage users, roles, and system configuration</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <Card key={stat.label}>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">{stat.label}</CardTitle>
                <div className={`p-2 rounded-lg ${stat.color}`}>
                  <Icon size={16} />
                </div>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stat.value}</div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">Management Tools</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Users size={16} /> Users
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/admin/users">
                <Button className="w-full" size="sm">Manage Users</Button>
              </Link>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Settings size={16} /> Roles
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/admin/roles-management">
                <Button className="w-full" size="sm">Manage Roles</Button>
              </Link>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <BarChart3 size={16} /> System
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/admin/system-health">
                <Button className="w-full" size="sm">System Health</Button>
              </Link>
            </CardContent>
          </Card>
        </div>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">Recent System Activity</h2>
        <Card>
          <CardContent className="pt-6">
            <div className="space-y-3">
              {DEMO_AUDIT_LOGS.slice(0, 5).map((log) => (
                <div key={log.id} className="flex justify-between items-start p-3 border border-border rounded text-sm">
                  <div>
                    <p className="font-medium capitalize">{log.userRole} • {log.action} {log.resource}</p>
                    <p className="text-xs text-muted-foreground">{formatDate(log.timestamp)}</p>
                  </div>
                  <Badge variant="outline">{log.resourceId.substring(0, 8)}...</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
