"use client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useState } from "react";
import toast from "react-hot-toast";

export default function ApplyLoanPage() {
  const [formData, setFormData] = useState({ amount: "", rate: "", months: "" });
  
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    toast.success("Loan application submitted! Bank will review soon.");
    setFormData({ amount: "", rate: "", months: "" });
  };

  return (
    <div className="max-w-2xl">
      <h1 className="text-3xl font-bold mb-6">Apply for Loan</h1>
      <Card>
        <CardHeader><CardTitle>Loan Application</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-sm font-medium mb-2 block">Select Collateral Land</label>
              <select className="w-full h-10 rounded-md border border-input bg-background px-3">
                <option>Land 1 - Downtown</option>
              </select>
            </div>
            <div>
              <label className="text-sm font-medium mb-2 block">Loan Amount ($)</label>
              <Input type="number" placeholder="100000" value={formData.amount} onChange={(e) => setFormData({...formData, amount: e.target.value})} />
            </div>
            <div>
              <label className="text-sm font-medium mb-2 block">Duration (Months)</label>
              <Input type="number" placeholder="60" value={formData.months} onChange={(e) => setFormData({...formData, months: e.target.value})} />
            </div>
            <Button type="submit" className="w-full">Apply for Loan</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
