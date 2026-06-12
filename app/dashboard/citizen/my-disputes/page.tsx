"use client";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export default function MyDisputesPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">My Disputes</h1>
      <Card>
        <CardContent className="pt-6">
          <p className="text-muted-foreground text-center py-8">No disputes filed yet</p>
          <div className="text-center">
            <Button>File a Dispute</Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
