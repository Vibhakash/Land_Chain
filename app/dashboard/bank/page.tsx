"use client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { DEMO_STATS, DEMO_LOANS } from "@/lib/demo-data";
import { formatCurrency } from "@/lib/utils";
import { TrendingUp, DollarSign, CheckCircle } from "lucide-react";

export default function BankDashboard() {
  const totalPortfolio = DEMO_LOANS.reduce((sum, l) => sum + (l.status === "active" ? l.loanAmount : 0), 0);
  
  const stats = [
    { label: "Loan Portfolio", value: formatCurrency(totalPortfolio), icon: DollarSign, color: "bg-green-500/20" },
    { label: "Active Loans", value: DEMO_STATS.activeLoans, icon: CheckCircle, color: "bg-blue-500/20" },
    { label: "Pending Applications", value: 1, icon: TrendingUp, color: "bg-amber-500/20" },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold mb-2">Bank Lending Dashboard</h1>
        <p className="text-muted-foreground">Manage loan applications and collateral</p>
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
              <CardTitle className="text-base">Loan Applications</CardTitle>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/bank/loan-applications">
                <Button className="w-full">Review (1)</Button>
              </Link>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Active Loans</CardTitle>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/bank/active-loans">
                <Button className="w-full">View ({DEMO_STATS.activeLoans})</Button>
              </Link>
            </CardContent>
          </Card>
        </div>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">Recent Applications</h2>
        <Card>
          <CardContent className="pt-6">
            <div className="space-y-3">
              {DEMO_LOANS.slice(0, 2).map((loan) => (
                <div key={loan.id} className="flex justify-between items-center p-3 border border-border rounded">
                  <div>
                    <p className="font-medium">{formatCurrency(loan.loanAmount)}</p>
                    <p className="text-xs text-muted-foreground">{loan.interestRate}% • {loan.durationMonths} months</p>
                  </div>
                  <Badge variant={loan.status === "pending" ? "secondary" : "default"} className="capitalize">{loan.status}</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
