"use client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { Button } from "@/components/ui/button";
import { Copy } from "lucide-react";
import { copyToClipboard } from "@/lib/utils";
import toast from "react-hot-toast";

export default function WalletInfoPage() {
  const { user } = useAuth();

  const handleCopy = async (text: string) => {
    const success = await copyToClipboard(text);
    if (success) toast.success("Copied to clipboard");
  };

  return (
    <div className="max-w-2xl">
      <h1 className="text-3xl font-bold mb-6">Wallet Information</h1>
      <Card>
        <CardHeader>
          <CardTitle>Connected Wallet</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="p-4 bg-secondary/50 rounded-lg">
            <p className="text-sm text-muted-foreground mb-1">Wallet Address</p>
            <div className="flex items-center gap-2">
              <code className="text-sm font-mono bg-background p-2 rounded flex-1">{user?.walletAddress}</code>
              <Button size="sm" variant="outline" onClick={() => handleCopy(user?.walletAddress || '')}>
                <Copy size={16} />
              </Button>
            </div>
          </div>
          <div className="p-3 bg-accent/20 rounded-lg text-sm text-muted-foreground">
            All blockchain transactions are signed with this wallet. Keep it secure.
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
