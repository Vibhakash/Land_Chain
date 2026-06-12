"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/hooks/use-auth";
import { useRouter } from "next/navigation";

export default function LandingPage() {
  const { isAuthenticated } = useAuth();
  const router = useRouter();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    if (isAuthenticated) {
      router.push("/dashboard");
    }
  }, [isAuthenticated, router]);

  if (!mounted) return null;

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Navigation */}
      <nav className="sticky top-0 z-50 border-b border-border bg-background/80 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <span className="text-primary-foreground font-bold text-lg">L</span>
            </div>
            <span className="font-bold text-xl">LandChain</span>
          </div>
          <div className="flex gap-4">
            <Link href="/auth/login">
              <Button variant="outline">Sign In</Button>
            </Link>
            <Link href="/auth/register">
              <Button>Get Started</Button>
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 sm:py-32">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
          <div className="animate-fade-in">
            <Badge className="mb-4">Blockchain-Powered Land Registry</Badge>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold text-balance mb-6 leading-tight">
              Immutable, Transparent Land Ownership on Blockchain
            </h1>
            <p className="text-lg text-muted-foreground mb-8 text-pretty max-w-xl">
              LandChain revolutionizes land registration with blockchain technology, ensuring transparent, secure, and tamper-proof property records accessible to citizens, government, banks, and auditors.
            </p>
            <div className="flex flex-col sm:flex-row gap-4">
              <Link href="/auth/register">
                <Button size="lg" className="w-full sm:w-auto">
                  Start Free Trial
                </Button>
              </Link>
              <Link href="#features">
                <Button size="lg" variant="outline" className="w-full sm:w-auto">
                  Learn More
                </Button>
              </Link>
            </div>
          </div>
          <div className="relative h-96 animate-slide-up">
            <Image
              src="/hero-blockchain.png"
              alt="Blockchain Land Registry"
              fill
              className="object-contain"
              priority
            />
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section className="bg-secondary/20 py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
            {[
              { label: "Lands Registered", value: "10,000+" },
              { label: "Active Users", value: "25,000+" },
              { label: "Transactions", value: "50,000+" },
              { label: "Uptime", value: "99.99%" },
            ].map((stat) => (
              <div key={stat.label} className="text-center">
                <div className="text-3xl sm:text-4xl font-bold text-primary mb-2">
                  {stat.value}
                </div>
                <div className="text-sm text-muted-foreground">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="text-center mb-16">
          <h2 className="text-3xl sm:text-4xl font-bold mb-4">Core Features</h2>
          <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
            Everything you need for secure, transparent land management
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {[
            {
              title: "Immutable Records",
              description: "All land records are permanently stored on blockchain, ensuring they cannot be tampered with or altered.",
              icon: "🔐",
            },
            {
              title: "Smart Contracts",
              description: "Automated transfer of land ownership through secure smart contracts with escrow protection.",
              icon: "⚡",
            },
            {
              title: "Role-Based Access",
              description: "Separate interfaces for citizens, government, banks, auditors, and admins with precise permissions.",
              icon: "👥",
            },
            {
              title: "Loan Management",
              description: "Seamless integration with lending institutions for collateralized loans using land as security.",
              icon: "🏦",
            },
            {
              title: "Dispute Resolution",
              description: "Independent auditors vote on disputes with weighted voting ensuring fair outcomes.",
              icon: "⚖️",
            },
            {
              title: "Digital Certificates",
              description: "Cryptographically signed certificates for ownership, transfers, and approvals stored on IPFS.",
              icon: "📄",
            },
          ].map((feature) => (
            <Card key={feature.title}>
              <CardHeader>
                <div className="text-4xl mb-4">{feature.icon}</div>
                <CardTitle>{feature.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-muted-foreground">{feature.description}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      {/* Roles Section */}
      <section className="bg-secondary/10 py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold mb-4">Built for Every Stakeholder</h2>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Tailored dashboards and workflows for each participant in the land registry ecosystem
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {[
              {
                role: "Citizens",
                description: "Register land, initiate transfers, apply for loans, track applications, and view digital certificates.",
              },
              {
                role: "Government",
                description: "Review registrations, approve transfers, manage deeds, verify authenticity, and oversee disputes.",
              },
              {
                role: "Banks",
                description: "Review loan applications, manage collateral, track repayments, and generate financial reports.",
              },
              {
                role: "Auditors",
                description: "Vote on disputes, review audit logs, verify transactions, and ensure system compliance.",
              },
            ].map((item) => (
              <Card key={item.role}>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Badge>{item.role}</Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-muted-foreground">{item.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Technology Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
          <div>
            <h2 className="text-3xl sm:text-4xl font-bold mb-6">
              Enterprise-Grade Security & Transparency
            </h2>
            <p className="text-muted-foreground mb-6 text-lg">
              Built on cutting-edge blockchain technology with end-to-end encryption, digital signatures, and complete audit trails.
            </p>
            <ul className="space-y-4">
              {[
                "Blockchain-based immutable records",
                "MetaMask wallet integration for secure transactions",
                "IPFS decentralized document storage",
                "Role-based access control (RBAC)",
                "Smart contract automation",
                "Complete transaction audit logs",
              ].map((item) => (
                <li key={item} className="flex gap-3">
                  <span className="text-primary font-bold">✓</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="relative h-96">
            <Image
              src="/secure-transactions.png"
              alt="Secure Transactions"
              fill
              className="object-contain"
            />
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="bg-primary text-primary-foreground py-20">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl sm:text-4xl font-bold mb-6">
            Ready to Transform Land Management?
          </h2>
          <p className="text-lg mb-8 text-primary-foreground/90 max-w-2xl mx-auto">
            Join thousands of users leveraging blockchain for transparent, secure land registration.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link href="/auth/register">
              <Button size="lg" variant="secondary">
                Get Started Now
              </Button>
            </Link>
            <Link href="/auth/login">
              <Button size="lg" variant="outline">
                Already a member? Sign In
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border bg-background">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8 mb-8">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <div className="w-6 h-6 rounded bg-primary flex items-center justify-center">
                  <span className="text-primary-foreground font-bold">L</span>
                </div>
                <span className="font-bold">LandChain</span>
              </div>
              <p className="text-sm text-muted-foreground">
                Blockchain-powered land registry for transparent property management.
              </p>
            </div>
            {[
              {
                title: "Product",
                links: ["Features", "Pricing", "Security", "Status"],
              },
              {
                title: "Company",
                links: ["About", "Blog", "Press", "Careers"],
              },
              {
                title: "Legal",
                links: ["Privacy", "Terms", "Compliance", "Contact"],
              },
            ].map((column) => (
              <div key={column.title}>
                <h4 className="font-semibold mb-4">{column.title}</h4>
                <ul className="space-y-2">
                  {column.links.map((link) => (
                    <li key={link}>
                      <a
                        href="#"
                        className="text-sm text-muted-foreground hover:text-foreground transition"
                      >
                        {link}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
          <div className="border-t border-border pt-8 flex flex-col sm:flex-row justify-between items-center gap-4">
            <p className="text-sm text-muted-foreground">
              © 2025 LandChain. All rights reserved.
            </p>
            <div className="flex gap-6">
              {["Twitter", "GitHub", "LinkedIn"].map((social) => (
                <a
                  key={social}
                  href="#"
                  className="text-sm text-muted-foreground hover:text-foreground transition"
                >
                  {social}
                </a>
              ))}
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
