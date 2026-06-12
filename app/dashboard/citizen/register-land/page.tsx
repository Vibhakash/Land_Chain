"use client";

import React, { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Upload } from "lucide-react";
import toast from "react-hot-toast";

export default function RegisterLandPage() {
  const [formData, setFormData] = useState({
    ownerName: "",
    area: "",
    areaUnit: "sqft",
    location: "",
    surveyNumber: "",
    mutationNumber: "",
  });
  const [files, setFiles] = useState<File[]>([]);
  const [uploadProgress, setUploadProgress] = useState(0);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFiles(Array.from(e.target.files));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!formData.ownerName || !formData.area || !formData.location || !formData.surveyNumber) {
      toast.error("Please fill all required fields");
      return;
    }

    if (files.length === 0) {
      toast.error("Please upload at least one document");
      return;
    }

    toast.success("Land registration submitted for government approval!");
    setFormData({
      ownerName: "",
      area: "",
      areaUnit: "sqft",
      location: "",
      surveyNumber: "",
      mutationNumber: "",
    });
    setFiles([]);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold mb-2">Register New Land</h1>
        <p className="text-muted-foreground">
          Add a new property to the blockchain registry
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <Card>
            <CardHeader>
              <CardTitle>Property Details</CardTitle>
              <CardDescription>Enter your land information</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="text-sm font-medium mb-2 block">Owner Name *</label>
                  <Input
                    name="ownerName"
                    placeholder="Your full name"
                    value={formData.ownerName}
                    onChange={handleInputChange}
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-medium mb-2 block">Area *</label>
                    <Input
                      type="number"
                      name="area"
                      placeholder="1500"
                      value={formData.area}
                      onChange={handleInputChange}
                    />
                  </div>
                  <div>
                    <label className="text-sm font-medium mb-2 block">Unit</label>
                    <select
                      name="areaUnit"
                      value={formData.areaUnit}
                      onChange={handleInputChange}
                      className="w-full h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
                    >
                      <option value="sqft">Square Feet</option>
                      <option value="sqm">Square Meters</option>
                      <option value="acres">Acres</option>
                      <option value="hectares">Hectares</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="text-sm font-medium mb-2 block">Location *</label>
                  <Input
                    name="location"
                    placeholder="City, District, State"
                    value={formData.location}
                    onChange={handleInputChange}
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-medium mb-2 block">Survey Number *</label>
                    <Input
                      name="surveyNumber"
                      placeholder="SN-2025-001"
                      value={formData.surveyNumber}
                      onChange={handleInputChange}
                    />
                  </div>
                  <div>
                    <label className="text-sm font-medium mb-2 block">Mutation Number</label>
                    <Input
                      name="mutationNumber"
                      placeholder="MN-2025-001"
                      value={formData.mutationNumber}
                      onChange={handleInputChange}
                    />
                  </div>
                </div>

                <Button type="submit" className="w-full">
                  Submit Registration
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>

        <div>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Upload size={20} />
                Upload Documents
              </CardTitle>
              <CardDescription>Upload title deed and supporting documents</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="border-2 border-dashed border-border rounded-lg p-6 text-center hover:border-primary transition cursor-pointer">
                <label className="cursor-pointer">
                  <input
                    type="file"
                    multiple
                    accept=".pdf,.jpg,.png"
                    onChange={handleFileChange}
                    className="hidden"
                  />
                  <div className="space-y-2">
                    <Upload size={24} className="mx-auto text-muted-foreground" />
                    <div className="text-sm">
                      <p className="font-medium">Click to upload</p>
                      <p className="text-muted-foreground">PDF, JPG, PNG</p>
                    </div>
                  </div>
                </label>
              </div>

              {files.length > 0 && (
                <div className="space-y-2">
                  <p className="text-sm font-medium">Uploaded Files:</p>
                  <div className="space-y-1">
                    {files.map((file, idx) => (
                      <div key={idx} className="flex items-center gap-2 p-2 bg-secondary/50 rounded text-sm">
                        <Badge variant="outline">{file.type.split("/")[1]?.toUpperCase()}</Badge>
                        <span className="truncate flex-1">{file.name}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="p-3 bg-accent/20 rounded-lg text-xs text-muted-foreground">
                Documents will be uploaded to IPFS for decentralized storage and cannot be altered.
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
