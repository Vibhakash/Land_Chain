"use client";

import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DEMO_LANDS } from "@/lib/demo-data";
import { formatDate } from "@/lib/utils";
import { Download, Eye } from "lucide-react";

export default function LandOwnershipPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold mb-2">My Land Properties</h1>
        <p className="text-muted-foreground">
          View and manage all your registered land properties
        </p>
      </div>

      <div className="space-y-4">
        {DEMO_LANDS.map((land) => (
          <Card key={land.id}>
            <CardContent className="pt-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h3 className="font-bold text-lg mb-2">{land.location}</h3>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Area:</span>
                      <span className="font-medium">
                        {land.area} {land.areaUnit}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Survey Number:</span>
                      <span className="font-medium">{land.surveyNumber}</span>
                    </div>
                    {land.mutationNumber && (
                      <div className="flex justify-between">
                        <span className="text-muted-foreground">Mutation Number:</span>
                        <span className="font-medium">{land.mutationNumber}</span>
                      </div>
                    )}
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Registered:</span>
                      <span className="font-medium">{formatDate(land.createdAt)}</span>
                    </div>
                  </div>
                </div>

                <div className="flex flex-col justify-between">
                  <div>
                    <div className="mb-3">
                      <Badge
                        variant={land.status === "approved" ? "default" : "secondary"}
                        className="capitalize"
                      >
                        {land.status}
                      </Badge>
                    </div>
                    {land.titleDeedHash && (
                      <div className="text-xs font-mono text-muted-foreground mb-2 p-2 bg-secondary/50 rounded">
                        Hash: {land.titleDeedHash.substring(0, 20)}...
                      </div>
                    )}
                  </div>

                  <div className="flex gap-2">
                    <Button size="sm" variant="outline" className="gap-2">
                      <Eye size={16} />
                      View Details
                    </Button>
                    <Button size="sm" variant="outline" className="gap-2">
                      <Download size={16} />
                      Download Certificate
                    </Button>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
