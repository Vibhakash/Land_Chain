"use client";
import { Card, CardContent } from "@/components/ui/card";
import { DEMO_CERTIFICATES } from "@/lib/demo-data";
import { formatDate } from "@/lib/utils";
import { Download } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function MyCertificatesPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Digital Certificates</h1>
      <div className="space-y-4">
        {DEMO_CERTIFICATES.map((cert) => (
          <Card key={cert.id}>
            <CardContent className="pt-6">
              <div className="flex justify-between items-center">
                <div>
                  <h3 className="font-bold capitalize">{cert.certificateType.replace(/_/g, ' ')}</h3>
                  <p className="text-sm text-muted-foreground">{cert.issuerName}</p>
                  <p className="text-xs text-muted-foreground mt-1">{formatDate(cert.issueDate)}</p>
                </div>
                <Button size="sm" variant="outline" className="gap-2"><Download size={16} />Download</Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
