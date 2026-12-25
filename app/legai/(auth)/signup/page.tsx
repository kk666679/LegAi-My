"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/components/auth-provider";
import { BRAND } from "@/lib/brand";
import { Logo } from "@/components/navigation/Logo";
import { Sparkles } from "lucide-react";

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 80);
}

export default function SignupPage() {
  const { signup, isAuthenticated } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [orgName, setOrgName] = useState("");
  const [orgSlug, setOrgSlug] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (isAuthenticated) router.replace("/legai");
  }, [isAuthenticated, router]);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError("");

    if (password.length < 12) {
      setError("Password must be at least 12 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);
    try {
      await signup({
        name,
        email,
        password,
        orgName,
        orgSlug: orgSlug || slugify(orgName),
      });
      router.push("/legai");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Sign up failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="relative w-full">
      <div aria-hidden="true" className="absolute inset-0 -z-10 glow-radial" />
      <div className="relative rounded-2xl border border-border/70 bg-card/60 p-6 shadow-xl shadow-primary/5 sm:p-8 backdrop-blur-sm">
        <div className="mb-8 text-center">
          <Link href="/" className="inline-flex items-center justify-center" aria-label={`${BRAND.name} home`}>
            <Logo variant="full" size="lg" />
          </Link>
          <h1 className="mt-6 font-heading text-2xl font-semibold text-foreground">
            Create your workspace
          </h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Start a new {BRAND.name} organisation
          </p>
        </div>

        <form onSubmit={onSubmit} className="flex flex-col gap-5">
          <div className="flex flex-col gap-2">
            <Label htmlFor="name">Full name</Label>
            <Input
              id="name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              required
              autoComplete="name"
              placeholder="Your name"
            />
          </div>

          <div className="flex flex-col gap-2">
            <Label htmlFor="email">Work email</Label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              autoComplete="email"
              placeholder="you@organisation.com"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-2">
              <Label htmlFor="orgName">Organisation</Label>
              <Input
                id="orgName"
                value={orgName}
                onChange={(event) => {
                  setOrgName(event.target.value);
                  if (!orgSlug) setOrgSlug(slugify(event.target.value));
                }}
                required
                autoComplete="organization"
                placeholder="Law firm"
              />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="orgSlug">Workspace slug</Label>
              <Input
                id="orgSlug"
                value={orgSlug}
                onChange={(event) => setOrgSlug(slugify(event.target.value))}
                required
                pattern="[a-z0-9]+(?:-[a-z0-9]+)*"
                placeholder="law-firm"
              />
            </div>
          </div>

          <div className="flex flex-col gap-2">
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              minLength={12}
              autoComplete="new-password"
              placeholder="At least 12 characters"
            />
          </div>

          <div className="flex flex-col gap-2">
            <Label htmlFor="confirmPassword">Confirm password</Label>
            <Input
              id="confirmPassword"
              type="password"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              required
              minLength={12}
              autoComplete="new-password"
              placeholder="Repeat your password"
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

          <Button
            type="submit"
            size="lg"
            className="w-full"
            disabled={loading}
          >
            {loading ? "Creating workspace…" : "Create workspace"}
          </Button>
        </form>

        <p className="mt-8 text-center text-sm text-muted-foreground">
          Already have a workspace?{" "}
          <Link href="/legai/login" className="font-medium text-primary hover:underline">
            Sign in
          </Link>
        </p>

        <p className="mt-6 text-center text-xs text-muted-foreground">
          By creating an account, you agree to our{" "}
          <Link href="/legai/terms" className="hover:underline">Terms of Service</Link>{" "}
          and{" "}
          <Link href="/legai/privacy" className="hover:underline">Privacy Policy</Link>.
        </p>
      </div>
    </div>
  );
}
