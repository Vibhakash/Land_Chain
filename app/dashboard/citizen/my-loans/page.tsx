"use client";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { DEMO_LOANS } from "@/lib/demo-data";
import { formatCurrency } from "@/lib/utils";

export default function MyLoansPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold mb-2">My Loans</h1>
        <p className="text-muted-foreground">Track your active and completed loans</p>
      </div>
      <div className="space-y-4">
        {DEMO_LOANS.map((loan) => (
          <Card key={loan.id}>
            <CardContent className="pt-6">
              <div className="flex justify-between items-center">
                <div>
                  <h3 className="font-bold">{formatCurrency(loan.loanAmount)}</h3>
                  <p className="text-sm text-muted-foreground">{loan.interestRate}% • {loan.durationMonths} months</p>
                </div>
                <Badge className="capitalize">{loan.status}</Badge>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
