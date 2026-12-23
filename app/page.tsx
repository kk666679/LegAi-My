import {
  Navbar,
  Hero,
  TrustBar,
  FeatureBento,
  AgentSwarm,
  ProductPathways,
  ProductDashboard,
  DraftingStudioPreview,
  RegulatoryTimeline,
  Security,
  Workflow,
  FinalCTA,
  SiteFooter,
} from "@/components/landing";

export default function Home() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <Navbar />
      <main>
        <Hero />
        <TrustBar />
        <FeatureBento />
        <AgentSwarm />
        <ProductPathways />
        <ProductDashboard />
        <DraftingStudioPreview />
        <RegulatoryTimeline />
        <Security />
        <Workflow />
        <FinalCTA />
      </main>
      <SiteFooter />
    </div>
  );
}
