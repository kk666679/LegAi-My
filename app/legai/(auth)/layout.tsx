export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="relative flex min-h-dvh items-center justify-center overflow-x-hidden bg-background px-4 py-10 sm:px-6 sm:py-12">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10 glow-radial" />
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10 bg-grid-faint opacity-50" />
      <div className="relative z-10 w-full max-w-[440px]">{children}</div>
    </div>
  );
}
