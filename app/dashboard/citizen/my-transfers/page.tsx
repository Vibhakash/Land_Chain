"use client";

import React from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DEMO_TRANSFERS, DEMO_LANDS } from "@/lib/demo-data";
import { formatCurrency, formatDate } from "@/lib/utils";
import { Eye } from "lucide-react";

export default function MyTransfersPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold mb-2">My Transfers</h1>
        <p className="text-muted-foreground">
          Track all your land transfer requests and their approval status
        </p>
      </div>

      <div className="space-y-4">
        {DEMO_TRANSFERS.map((transfer) => {
          const land = DEMO_LANDS.find((l) => l.id === transfer.landId);
          return (
            <Card key={transfer.id}>
              <CardContent className="pt-6">
                <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                  <div className="flex-1">
                    <h3 className="font-bold text-lg mb-2">{land?.location || "Unknown Location"}</h3>
                    <div className="grid grid-cols-2 gap-4 text-sm text-muted-foreground">
                      <div>
                        <span className="block text-foreground font-medium">
                          {formatCurrency(transfer.escrowAmount)}
                        </span>
                        <span className="text-xs">Escrow Amount</span>
                      </div>
                      <div>
                        <span className="block text-foreground font-medium capitalize">
                          {transfer.paymentStatus}
                        </span>
                        <span className="text-xs">Payment Status</span>
                      </div>
                      <div>
                        <span className="block text-foreground font-medium">
                          {formatDate(transfer.createdAt)}
                        </span>
                        <span className="text-xs">Initiated</span>
                      </div>
                      <div>
                        <span className="block text-foreground font-medium capitalize">
                          {transfer.status}
                        </span>
                        <span className="text-xs">Approval Status</span>
                      </div>
                    </div>
                  </div>

                  <div className="flex flex-col gap-2">
                    <Badge
                      variant={transfer.status === "approved" ? "default" : "secondary"}
                      className="capitalize"
                    >
                      {transfer.status}
                    </Badge>
                    <Button size="sm" variant="outline" className="gap-2">
                      <Eye size={16} />
                      Details
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
