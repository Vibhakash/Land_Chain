"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { apiClient } from "@/lib/api-client";
import { STORAGE_KEYS, ROLE_DESCRIPTIONS } from "@/lib/constants";
import { UserRole } from "@/lib/types";
import toast from "react-hot-toast";

export default function RegisterPage() {
  const router = useRouter();
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
    role: "" as UserRole | "",
    walletAddress: "",
  });
  const [isLoading, setIsLoading] = useState(false);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleRoleSelect = (role: UserRole) => {
    setFormData((prev) => ({ ...prev, role }));
  };

  const handleConnectWallet = async () => {
    if (typeof window === "undefined" || !window.ethereum) {
      toast.error("MetaMask not found. Please install MetaMask.");
      return;
    }

    try {
      const accounts = await window.ethereum.request({
        method: "eth_requestAccounts",
      });

      if (accounts.length > 0) {
        setFormData((prev) => ({ ...prev, walletAddress: accounts[0] }));
        toast.success(`Wallet connected: ${accounts[0].substring(0, 10)}...`);
      }
    } catch (error: any) {
      toast.error("Failed to connect wallet");
    }
  };

  const validateStep1 = () => {
    if (!formData.name.trim()) {
      toast.error("Please enter your name");
      return false;
    }
    if (!formData.email.includes("@")) {
      toast.error("Please enter a valid email");
      return false;
    }
    if (formData.password.length < 8) {
      toast.error("Password must be at least 8 characters");
      return false;
    }
    if (formData.password !== formData.confirmPassword) {
      toast.error("Passwords do not match");
      return false;
    }
    return true;
  };

  const validateStep2 = () => {
    if (!formData.role) {
      toast.error("Please select a role");
      return false;
    }
    return true;
  };

  const validateStep3 = () => {
    if (!formData.walletAddress) {
      toast.error("Please connect your MetaMask wallet");
      return false;
    }
    return true;
  };

  const handleNext = () => {
    if (step === 1 && !validateStep1()) return;
    if (step === 2 && !validateStep2()) return;
    setStep(step + 1);
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateStep3()) return;

    setIsLoading(true);
    try {
      const response = await apiClient.post("/api/auth/register", {
        name: formData.name,
        email: formData.email,
        password: formData.password,
        role: formData.role,
        walletAddress: formData.walletAddress,
      });

      if (response.data.success) {
        const { user, token } = response.data.data;
        localStorage.setItem(STORAGE_KEYS.AUTH_TOKEN, token);
        localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(user));
        localStorage.setItem(STORAGE_KEYS.WALLET_ADDRESS, formData.walletAddress);
        toast.success("Registration successful! Welcome to LandChain!");
        router.push("/dashboard");
      } else {
        toast.error(response.data.error || "Registration failed");
      }
    } catch (error: any) {
      toast.error(error.response?.data?.error || "An error occurred during registration");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-background to-secondary/10 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="flex items-center justify-center gap-2 mb-8">
          <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
            <span className="text-primary-foreground font-bold">L</span>
          </div>
          <span className="font-bold text-xl">LandChain</span>
        </div>

        {/* Progress */}
        <div className="flex gap-2 mb-6">
          {[1, 2, 3].map((s) => (
            <div
              key={s}
              className={`h-2 flex-1 rounded-full transition ${
                s <= step ? "bg-primary" : "bg-border"
              }`}
            />
          ))}
        </div>

        <Card>
          <CardHeader>
            <CardTitle>
              {step === 1 ? "Create Account" : step === 2 ? "Select Role" : "Connect Wallet"}
            </CardTitle>
            <CardDescription>
              {step === 1
                ? "Enter your details"
                : step === 2
                ? "Choose your role in the ecosystem"
                : "Connect your MetaMask wallet for secure transactions"}
            </CardDescription>
          </CardHeader>
          <CardContent>
            {/* Step 1: Account Details */}
            {step === 1 && (
              <div className="space-y-4">
                <div>
                  <label className="text-sm font-medium mb-2 block">Full Name</label>
                  <Input
                    name="name"
                    placeholder="John Doe"
                    value={formData.name}
                    onChange={handleInputChange}
                  />
                </div>
                <div>
                  <label className="text-sm font-medium mb-2 block">Email</label>
                  <Input
                    type="email"
                    name="email"
                    placeholder="your@email.com"
                    value={formData.email}
                    onChange={handleInputChange}
                  />
                </div>
                <div>
                  <label className="text-sm font-medium mb-2 block">Password</label>
                  <Input
                    type="password"
                    name="password"
                    placeholder="••••••••"
                    value={formData.password}
                    onChange={handleInputChange}
                  />
                </div>
                <div>
                  <label className="text-sm font-medium mb-2 block">
                    Confirm Password
                  </label>
                  <Input
                    type="password"
                    name="confirmPassword"
                    placeholder="••••••••"
                    value={formData.confirmPassword}
                    onChange={handleInputChange}
                  />
                </div>
                <Button onClick={handleNext} className="w-full">
                  Continue
                </Button>
              </div>
            )}

            {/* Step 2: Role Selection */}
            {step === 2 && (
              <div className="space-y-4">
                {Object.entries(ROLE_DESCRIPTIONS).map(([role, description]) => (
                  <button
                    key={role}
                    onClick={() => handleRoleSelect(role as UserRole)}
                    className={`w-full p-4 rounded-lg border-2 text-left transition ${
                      formData.role === role
                        ? "border-primary bg-primary/10"
                        : "border-border hover:border-muted-foreground"
                    }`}
                  >
                    <div className="font-medium capitalize">{role}</div>
                    <div className="text-sm text-muted-foreground">{description}</div>
                  </button>
                ))}
                <div className="flex gap-2">
                  <Button
                    onClick={() => setStep(1)}
                    variant="outline"
                    className="flex-1"
                  >
                    Back
                  </Button>
                  <Button onClick={handleNext} className="flex-1">
                    Continue
                  </Button>
                </div>
              </div>
            )}

            {/* Step 3: Wallet Connection */}
            {step === 3 && (
              <form onSubmit={handleRegister} className="space-y-4">
                <div className="p-4 bg-secondary/20 rounded-lg border border-border">
                  <p className="text-sm font-medium mb-2">Connected Wallet</p>
                  {formData.walletAddress ? (
                    <p className="text-sm font-mono text-primary">
                      {formData.walletAddress}
                    </p>
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      No wallet connected yet
                    </p>
                  )}
                </div>
                <Button
                  type="button"
                  onClick={handleConnectWallet}
                  variant="outline"
                  className="w-full"
                >
                  {formData.walletAddress ? "Change Wallet" : "Connect MetaMask"}
                </Button>
                <div className="p-3 bg-accent/20 rounded-lg text-sm text-muted-foreground">
                  <p>
                    Your wallet will be linked to your account and used for signing
                    transactions on the blockchain.
                  </p>
                </div>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    onClick={() => setStep(2)}
                    variant="outline"
                    className="flex-1"
                  >
                    Back
                  </Button>
                  <Button
                    type="submit"
                    disabled={isLoading || !formData.walletAddress}
                    className="flex-1"
                  >
                    {isLoading ? "Creating account..." : "Complete Registration"}
                  </Button>
                </div>
              </form>
            )}
          </CardContent>
        </Card>

        {/* Sign In Link */}
        <div className="mt-6 text-center text-sm">
          <span className="text-muted-foreground">Already have an account? </span>
          <Link href="/auth/login" className="text-primary font-medium hover:underline">
            Sign in
          </Link>
        </div>
      </div>
    </div>
  );
}

// Add MetaMask type declaration
declare global {
  interface Window {
    ethereum?: any;
  }
}
