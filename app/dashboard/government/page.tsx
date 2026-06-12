"use client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { DEMO_STATS, DEMO_LANDS } from "@/lib/demo-data";
import { CheckCircle, Clock, AlertCircle } from "lucide-react";

export default function GovernmentDashboard() {
  const stats = [
    { label: "Pending Registrations", value: DEMO_STATS.pendingLands, icon: Clock, color: "bg-amber-500/20" },
    { label: "Approved Records", value: DEMO_STATS.approvedLands, icon: CheckCircle, color: "bg-green-500/20" },
    { label: "Pending Transfers", value: 2, icon: AlertCircle, color: "bg-red-500/20" },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold mb-2">Government Registry Dashboard</h1>
        <p className="text-muted-foreground">Manage land registrations, transfers, and verify deeds</p>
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
              <CardTitle className="text-base">Pending Registrations</CardTitle>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/government/pending-registrations">
                <Button className="w-full">Review ({DEMO_STATS.pendingLands})</Button>
              </Link>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Dispute Oversight</CardTitle>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/government/dispute-oversight">
                <Button className="w-full">View Disputes</Button>
              </Link>
            </CardContent>
          </Card>
        </div>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">Recent Submissions</h2>
        <Card>
          <CardContent className="pt-6">
            <div className="space-y-3">
              {DEMO_LANDS.filter(l => l.status === "pending").map((land) => (
                <div key={land.id} className="flex justify-between items-center p-3 border border-border rounded">
                  <div>
                    <p className="font-medium">{land.location}</p>
                    <p className="text-xs text-muted-foreground">{land.surveyNumber}</p>
                  </div>
                  <Badge variant="secondary">Pending</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
