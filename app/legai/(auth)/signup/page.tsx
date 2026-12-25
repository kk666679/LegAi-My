"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AlertCircle, Eye, EyeOff, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/components/auth-provider";
import { BRAND } from "@/lib/brand";
import { Logo } from "@/components/navigation/Logo";

const PASSWORD_MIN_LENGTH = 12;

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 80);
}

export default function SignupPage() {
  const { signup, isAuthenticated, isLoading } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [orgName, setOrgName] = useState("");
  const [orgSlug, setOrgSlug] = useState("");
  const [slugEdited, setSlugEdited] = useState(false);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!isLoading && isAuthenticated) router.replace("/legai");
  }, [isAuthenticated, isLoading, router]);

  function validate() {
    const nextErrors: Record<string, string> = {};
    const normalizedEmail = email.trim();
    const normalizedOrgName = orgName.trim();
    const normalizedSlug = (orgSlug || slugify(orgName)).trim();

    if (!name.trim()) nextErrors.name = "Full name is required.";
    if (!normalizedEmail) nextErrors.email = "Work email is required.";
    if (!normalizedOrgName) nextErrors.orgName = "Organisation name is required.";
    if (!normalizedSlug) {
      nextErrors.orgSlug = "Workspace slug is required.";
    } else if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(normalizedSlug)) {
      nextErrors.orgSlug = "Use lowercase letters, numbers, and hyphens only.";
    }
    if (!password) {
      nextErrors.password = "Password is required.";
    } else if (password.length < PASSWORD_MIN_LENGTH) {
      nextErrors.password = `Password must be at least ${PASSWORD_MIN_LENGTH} characters.`;
    }
    if (!confirmPassword) {
      nextErrors.confirmPassword = "Confirm your password.";
    } else if (password !== confirmPassword) {
      nextErrors.confirmPassword = "Passwords do not match.";
    }

    setFieldErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (loading) return;

    setError("");
    if (!validate()) return;

    const normalizedOrgSlug = (orgSlug || slugify(orgName)).trim();
    setLoading(true);
    try {
      await signup({
        name: name.trim(),
        email: email.trim().toLowerCase(),
        password,
        orgName: orgName.trim(),
        orgSlug: normalizedOrgSlug,
      });
      router.replace("/legai");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Unable to create workspace. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  function onOrgNameChange(value: string) {
    setOrgName(value);
    if (!slugEdited) setOrgSlug(slugify(value));
    if (fieldErrors.orgName || fieldErrors.orgSlug) {
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next.orgName;
        if (!slugEdited) delete next.orgSlug;
        return next;
      });
    }
  }

  function onSlugChange(value: string) {
    setSlugEdited(true);
    setOrgSlug(slugify(value));
    if (fieldErrors.orgSlug) {
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next.orgSlug;
        return next;
      });
    }
  }

  function clearFieldError(field: string) {
    setFieldErrors((prev) => {
      if (!prev[field]) return prev;
      const next = { ...prev };
      delete next[field];
      return next;
    });
  }

  return (
    <div className="rounded-2xl border border-border/70 bg-card/70 p-6 shadow-xl shadow-primary/5 backdrop-blur-sm sm:p-8">
      <div className="mb-8 text-center">
        <Link href="/" className="inline-flex items-center justify-center rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" aria-label={`${BRAND.name} home`}>
          <Logo variant="full" size="lg" />
        </Link>
        <h1 className="mt-6 font-heading text-2xl font-semibold tracking-tight text-foreground">
          Create your workspace
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Start a new {BRAND.name} organisation.
        </p>
      </div>

      <form onSubmit={onSubmit} className="space-y-5" noValidate>
        <div className="space-y-2">
          <Label htmlFor="name">Full name</Label>
          <Input
            id="name"
            name="name"
            value={name}
            onChange={(event) => {
              setName(event.target.value);
              clearFieldError("name");
            }}
            required
            autoComplete="name"
            placeholder="Your name"
            disabled={loading}
            aria-invalid={Boolean(fieldErrors.name)}
            aria-describedby={fieldErrors.name ? "name-error" : undefined}
            className="h-10"
            maxLength={100}
          />
          {fieldErrors.name && <p id="name-error" className="text-xs text-destructive">{fieldErrors.name}</p>}
        </div>

        <div className="space-y-2">
          <Label htmlFor="email">Work email</Label>
          <Input
            id="email"
            name="email"
            type="email"
            inputMode="email"
            value={email}
            onChange={(event) => {
              setEmail(event.target.value);
              clearFieldError("email");
            }}
            required
            autoComplete="email"
            autoCapitalize="none"
            spellCheck={false}
            placeholder="you@organisation.com"
            disabled={loading}
            aria-invalid={Boolean(fieldErrors.email)}
            aria-describedby={fieldErrors.email ? "email-error" : undefined}
            className="h-10"
            maxLength={254}
          />
          {fieldErrors.email && <p id="email-error" className="text-xs text-destructive">{fieldErrors.email}</p>}
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="orgName">Organisation</Label>
            <Input
              id="orgName"
              name="orgName"
              value={orgName}
              onChange={(event) => onOrgNameChange(event.target.value)}
              required
              autoComplete="organization"
              placeholder="Your law firm"
              disabled={loading}
              aria-invalid={Boolean(fieldErrors.orgName)}
              aria-describedby={fieldErrors.orgName ? "orgName-error" : undefined}
              className="h-10"
              maxLength={120}
            />
            {fieldErrors.orgName && <p id="orgName-error" className="text-xs text-destructive">{fieldErrors.orgName}</p>}
          </div>
          <div className="space-y-2">
            <Label htmlFor="orgSlug">Workspace URL</Label>
            <Input
              id="orgSlug"
              name="orgSlug"
              value={orgSlug}
              onChange={(event) => onSlugChange(event.target.value)}
              required
              autoComplete="off"
              autoCapitalize="none"
              spellCheck={false}
              placeholder="your-firm"
              disabled={loading}
              aria-invalid={Boolean(fieldErrors.orgSlug)}
              aria-describedby={fieldErrors.orgSlug ? "orgSlug-error" : "orgSlug-hint"}
              className="h-10"
              maxLength={80}
            />
            {fieldErrors.orgSlug ? (
              <p id="orgSlug-error" className="text-xs text-destructive">{fieldErrors.orgSlug}</p>
            ) : (
              <p id="orgSlug-hint" className="text-xs text-muted-foreground">Lowercase letters, numbers, and hyphens.</p>
            )}
          </div>
        </div>

        <div className="space-y-2">
          <Label htmlFor="password">Password</Label>
          <div className="relative">
            <Input
              id="password"
              name="password"
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(event) => {
                setPassword(event.target.value);
                clearFieldError("password");
                if (confirmPassword) clearFieldError("confirmPassword");
              }}
              required
              minLength={PASSWORD_MIN_LENGTH}
              autoComplete="new-password"
              placeholder={`At least ${PASSWORD_MIN_LENGTH} characters`}
              disabled={loading}
              aria-invalid={Boolean(fieldErrors.password)}
              aria-describedby={fieldErrors.password ? "password-error" : "password-hint"}
              className="h-10 pr-10"
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              className="absolute right-2 top-1/2 inline-flex size-8 -translate-y-1/2 items-center justify-center rounded-md text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none"
              aria-label={showPassword ? "Hide password" : "Show password"}
              aria-pressed={showPassword}
              disabled={loading}
            >
              {showPassword ? <EyeOff className="size-4" aria-hidden="true" /> : <Eye className="size-4" aria-hidden="true" />}
            </button>
          </div>
          {fieldErrors.password ? (
            <p id="password-error" className="text-xs text-destructive">{fieldErrors.password}</p>
          ) : (
            <p id="password-hint" className="text-xs text-muted-foreground">Use at least {PASSWORD_MIN_LENGTH} characters.</p>
          )}
        </div>

        <div className="space-y-2">
          <Label htmlFor="confirmPassword">Confirm password</Label>
          <div className="relative">
            <Input
              id="confirmPassword"
              name="confirmPassword"
              type={showConfirmPassword ? "text" : "password"}
              value={confirmPassword}
              onChange={(event) => {
                setConfirmPassword(event.target.value);
                clearFieldError("confirmPassword");
              }}
              required
              minLength={PASSWORD_MIN_LENGTH}
              autoComplete="new-password"
              placeholder="Repeat your password"
              disabled={loading}
              aria-invalid={Boolean(fieldErrors.confirmPassword)}
              aria-describedby={fieldErrors.confirmPassword ? "confirmPassword-error" : undefined}
              className="h-10 pr-10"
            />
            <button
              type="button"
              onClick={() => setShowConfirmPassword((v) => !v)}
              className="absolute right-2 top-1/2 inline-flex size-8 -translate-y-1/2 items-center justify-center rounded-md text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none"
              aria-label={showConfirmPassword ? "Hide confirm password" : "Show confirm password"}
              aria-pressed={showConfirmPassword}
              disabled={loading}
            >
              {showConfirmPassword ? <EyeOff className="size-4" aria-hidden="true" /> : <Eye className="size-4" aria-hidden="true" />}
            </button>
          </div>
          {fieldErrors.confirmPassword && <p id="confirmPassword-error" className="text-xs text-destructive">{fieldErrors.confirmPassword}</p>}
        </div>

        {error && (
          <div role="alert" aria-live="polite" className="rounded-lg border border-destructive/25 bg-destructive/10 px-3 py-2.5 text-sm text-destructive">
            <div className="flex items-start gap-2">
              <AlertCircle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
              <span>{error}</span>
            </div>
          </div>
        )}

        <Button type="submit" size="lg" className="h-10 w-full" disabled={loading}>
          {loading ? (
            <span className="flex items-center gap-2">
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
              Creating workspace…
            </span>
          ) : (
            "Create workspace"
          )}
        </Button>
      </form>

      <p className="mt-8 text-center text-sm text-muted-foreground">
        Already have a workspace?{" "}
        <Link href="/legai/login" className="font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-sm">
          Sign in
        </Link>
      </p>

      <p className="mt-6 text-center text-xs leading-relaxed text-muted-foreground">
        By creating an account, you agree to our{" "}
        <Link href="/legai/terms" className="underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-sm">Terms of Service</Link>{" "}
        and{" "}
        <Link href="/legai/privacy" className="underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-sm">Privacy Policy</Link>.
      </p>
    </div>
  );
}
