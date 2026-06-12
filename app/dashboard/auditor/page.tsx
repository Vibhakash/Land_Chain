"use client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { DEMO_STATS, DEMO_DISPUTES, DEMO_AUDIT_LOGS } from "@/lib/demo-data";
import { formatDate } from "@/lib/utils";
import { Vote, ClipboardList, BarChart3 } from "lucide-react";

export default function AuditorDashboard() {
  const votingDisputes = DEMO_DISPUTES.filter(d => d.status === "voting").length;
  
  const stats = [
    { label: "Disputes to Vote", value: votingDisputes, icon: Vote, color: "bg-blue-500/20" },
    { label: "Total Disputes", value: DEMO_STATS.totalDisputes, icon: ClipboardList, color: "bg-purple-500/20" },
    { label: "Audit Events", value: DEMO_AUDIT_LOGS.length, icon: BarChart3, color: "bg-green-500/20" },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold mb-2">Auditor Dashboard</h1>
        <p className="text-muted-foreground">Vote on disputes and review system audit logs</p>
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
        <h2 className="text-xl font-bold mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Voting Disputes</CardTitle>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/auditor/dispute-voting">
                <Button className="w-full">Vote ({votingDisputes})</Button>
              </Link>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Audit Logs</CardTitle>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/auditor/audit-logs">
                <Button className="w-full">View Logs</Button>
              </Link>
            </CardContent>
          </Card>
        </div>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">Recent Audit Events</h2>
        <Card>
          <CardContent className="pt-6">
            <div className="space-y-3">
              {DEMO_AUDIT_LOGS.slice(0, 3).map((log) => (
                <div key={log.id} className="flex justify-between items-start p-3 border border-border rounded">
                  <div>
                    <p className="font-medium capitalize">{log.action} • {log.resource}</p>
                    <p className="text-xs text-muted-foreground">{formatDate(log.timestamp)}</p>
                  </div>
                  <Badge variant="outline" className="capitalize">{log.userRole}</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
