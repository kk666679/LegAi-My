"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/components/auth-provider";
import { BRAND } from "@/lib/brand";
import { Logo, LawMateMark } from "@/components/navigation/Logo";
import { Sparkles } from "lucide-react";

export default function LoginPage() {
  return (
    <Suspense fallback={null}>
      <LoginForm />
    </Suspense>
  );
}

function LoginForm() {
  const { login, isAuthenticated } = useAuth();
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (isAuthenticated) router.replace("/legai");
  }, [isAuthenticated, router]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(email, password);
      router.push(params.get("next") || "/legai");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-12 bg-background">
      <div className="w-full max-w-md">
        {/* Background brand accents */}
        <div aria-hidden="true" className="absolute inset-0 -z-10 glow-radial" />
        <div aria-hidden="true" className="absolute inset-0 -z-10 bg-grid-faint opacity-50" />

        <div className="relative rounded-2xl border border-border/70 bg-card/60 p-6 shadow-xl shadow-primary/5 sm:p-8 backdrop-blur-sm">
          <div className="mb-8 text-center">
            <Link href="/" className="inline-flex items-center justify-center" aria-label={`${BRAND.name} home`}>
              <Logo variant="full" size="lg" />
            </Link>
            <h1 className="mt-6 font-heading text-2xl font-semibold text-foreground">Welcome back</h1>
            <p className="mt-2 text-sm text-muted-foreground">Sign in to your {BRAND.name} workspace</p>
          </div>

          <form onSubmit={onSubmit} className="flex flex-col gap-5">
            <div className="flex flex-col gap-2">
              <Label htmlFor="email" className="text-sm font-medium text-foreground">
                Work email
              </Label>
              <div className="relative">
                <Input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@organisation.com"
                  className="focus:ring-2 focus:ring-primary/20"
                  autoComplete="email"
                />
              </div>
            </div>

            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="password" className="text-sm font-medium text-foreground">
                  Password
                </Label>
                <span className="text-sm text-muted-foreground">
                  Contact your workspace administrator
                </span>
              </div>
              <Input
                id="password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="focus:ring-2 focus:ring-primary/20"
                autoComplete="current-password"
              />
            </div>

            {error && (
              <div className="error-state p-4 rounded-lg bg-destructive/10 border border-destructive/20">
                <div className="flex items-center gap-2 text-sm text-destructive">
                  <Sparkles className="size-4" aria-hidden="true" />
                  <span>{error}</span>
                </div>
              </div>
            )}

            <Button type="submit" size="lg" className="w-full bg-gradient-to-r from-[hsl(var(--brand-blue))] to-[hsl(var(--brand-indigo))] hover:from-[hsl(var(--brand-blue-dark))] hover:to-[hsl(var(--brand-indigo))] shadow-[0_10px_30px_-12px_hsl(var(--brand-blue)/0.4)] transition-all" disabled={loading}>
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" aria-hidden="true">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  Signing in…
                </span>
              ) : (
                "Sign in"
              )}
            </Button>
          </form>

          <p className="mt-8 text-center text-sm text-muted-foreground">
            New here?{" "}
            <Link href="/legai/signup" className="font-medium text-primary hover:underline">
              Create a workspace
            </Link>
          </p>

          <p className="mt-6 text-center text-xs text-muted-foreground">
            By signing in, you agree to our{" "}
            <Link href="/legai/terms" className="hover:underline">Terms of Service</Link>{" "}
            and{" "}
            <Link href="/legai/privacy" className="hover:underline">Privacy Policy</Link>
            .
          </p>
        </div>
      </div>
    </div>
  );
}