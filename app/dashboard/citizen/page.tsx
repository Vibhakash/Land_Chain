"use client";

import React from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { DEMO_STATS, DEMO_LANDS, DEMO_LOANS, DEMO_TRANSFERS } from "@/lib/demo-data";
import { formatCurrency } from "@/lib/utils";
import { FileText, MapPin, Banknote, AlertCircle } from "lucide-react";

export default function CitizenDashboard() {
  const stats = [
    {
      label: "Land Properties",
      value: DEMO_STATS.approvedLands,
      icon: MapPin,
      color: "bg-blue-500/20 text-blue-600 dark:text-blue-400",
    },
    {
      label: "Active Loans",
      value: DEMO_STATS.activeLoans,
      icon: Banknote,
      color: "bg-green-500/20 text-green-600 dark:text-green-400",
    },
    {
      label: "Pending Transfers",
      value: DEMO_TRANSFERS.filter((t) => t.status === "pending").length,
      icon: FileText,
      color: "bg-amber-500/20 text-amber-600 dark:text-amber-400",
    },
    {
      label: "Active Disputes",
      value: 0,
      icon: AlertCircle,
      color: "bg-red-500/20 text-red-600 dark:text-red-400",
    },
  ];

  return (
    <div className="space-y-8">
      {/* Welcome Section */}
      <div>
        <h1 className="text-3xl font-bold mb-2">Welcome to Your Dashboard</h1>
        <p className="text-muted-foreground">
          Manage your land properties, transfers, loans, and certificates all in one place.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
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

      {/* Quick Actions */}
      <div>
        <h2 className="text-xl font-bold mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card className="hover:border-primary transition">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <MapPin size={20} className="text-primary" />
                Register Land
              </CardTitle>
              <CardDescription>Add a new property to your portfolio</CardDescription>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/citizen/register-land">
                <Button className="w-full">Register Land</Button>
              </Link>
            </CardContent>
          </Card>

          <Card className="hover:border-primary transition">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <FileText size={20} className="text-primary" />
                Initiate Transfer
              </CardTitle>
              <CardDescription>Sell your property to another person</CardDescription>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/citizen/initiate-transfer">
                <Button className="w-full">New Transfer</Button>
              </Link>
            </CardContent>
          </Card>

          <Card className="hover:border-primary transition">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Banknote size={20} className="text-primary" />
                Apply for Loan
              </CardTitle>
              <CardDescription>Use your land as collateral</CardDescription>
            </CardHeader>
            <CardContent>
              <Link href="/dashboard/citizen/apply-loan">
                <Button className="w-full">Apply Loan</Button>
              </Link>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Recent Properties */}
      <div>
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-bold">Your Properties</h2>
          <Link href="/dashboard/citizen/land-ownership">
            <Button variant="outline" size="sm">
              View All
            </Button>
          </Link>
        </div>
        <Card>
          <CardContent className="pt-6">
            <div className="space-y-4">
              {DEMO_LANDS.slice(0, 3).map((land) => (
                <div
                  key={land.id}
                  className="flex items-center justify-between p-4 border border-border rounded-lg hover:bg-secondary/5 transition"
                >
                  <div>
                    <div className="font-semibold">{land.location}</div>
                    <div className="text-sm text-muted-foreground">
                      {land.area} {land.areaUnit} • Survey: {land.surveyNumber}
                    </div>
                  </div>
                  <Badge
                    variant={land.status === "approved" ? "default" : "secondary"}
                    className="capitalize"
                  >
                    {land.status}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Recent Loans */}
      <div>
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-bold">Your Loans</h2>
          <Link href="/dashboard/citizen/my-loans">
            <Button variant="outline" size="sm">
              View All
            </Button>
          </Link>
        </div>
        <Card>
          <CardContent className="pt-6">
            <div className="space-y-4">
              {DEMO_LOANS.slice(0, 2).map((loan) => (
                <div
                  key={loan.id}
                  className="flex items-center justify-between p-4 border border-border rounded-lg hover:bg-secondary/5 transition"
                >
                  <div>
                    <div className="font-semibold">
                      Loan: {formatCurrency(loan.loanAmount)}
                    </div>
                    <div className="text-sm text-muted-foreground">
                      {loan.interestRate}% interest • {loan.durationMonths} months
                    </div>
                  </div>
                  <Badge
                    variant={loan.status === "active" ? "default" : "secondary"}
                    className="capitalize"
                  >
                    {loan.status}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card className="bg-primary/10 border-primary/20">
          <CardHeader>
            <CardTitle className="text-base">Blockchain Security</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            All your property records are secured on the blockchain and cannot be altered or lost.
          </CardContent>
        </Card>
        <Card className="bg-accent/10 border-accent/20">
          <CardHeader>
            <CardTitle className="text-base">Instant Verification</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            Digital certificates prove ownership instantly to banks, government, and other parties.
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
