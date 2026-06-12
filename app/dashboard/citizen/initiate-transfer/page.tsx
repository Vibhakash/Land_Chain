"use client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useState } from "react";
import toast from "react-hot-toast";

export default function InitiateTransferPage() {
  const [formData, setFormData] = useState({ landId: "", buyerEmail: "", amount: "" });
  
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    toast.success("Transfer initiated! Awaiting government approval.");
    setFormData({ landId: "", buyerEmail: "", amount: "" });
  };

  return (
    <div className="max-w-2xl">
      <h1 className="text-3xl font-bold mb-6">Initiate Land Transfer</h1>
      <Card>
        <CardHeader>
          <CardTitle>Transfer Details</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-sm font-medium mb-2 block">Select Land Property</label>
              <select className="w-full h-10 rounded-md border border-input bg-background px-3">
                <option>Land 1 - Downtown District</option>
                <option>Land 2 - Suburban Area</option>
              </select>
            </div>
            <div>
              <label className="text-sm font-medium mb-2 block">Buyer Email</label>
              <Input placeholder="buyer@email.com" value={formData.buyerEmail} onChange={(e) => setFormData({...formData, buyerEmail: e.target.value})} />
            </div>
            <div>
              <label className="text-sm font-medium mb-2 block">Escrow Amount ($)</label>
              <Input type="number" placeholder="250000" value={formData.amount} onChange={(e) => setFormData({...formData, amount: e.target.value})} />
            </div>
            <Button type="submit" className="w-full">Initiate Transfer</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
