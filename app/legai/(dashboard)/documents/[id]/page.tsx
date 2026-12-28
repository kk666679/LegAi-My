"use client";

import * as React from "react";
import { useParams, useRouter } from "next/navigation";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { apiClient } from "@/clients";
import { PageHeader } from "@/components/shared/PageHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { ScrollArea } from "@/components/ui/scroll-area";
import { EmptyState } from "@/components/shared/EmptyState";
import Link from "next/link";
import { formatDate } from "@/lib/lawmate/utils";
import { cn } from "@/lib/utils";
import { useTranslation } from "@/i18n/hooks/use-translation";
import { FileText, FileText as FileTextIcon, History, Search, Sparkles, FileSignature } from "lucide-react";

const DOC_STATUS = ["draft", "review", "approved", "archived"] as const;
const STATUS_LABELS: Record<string, string> = {
  draft: "draft",
  review: "review",
  approved: "approved",
  archived: "archived",
};
const STATUS_COLORS: Record<string, string> = {
  draft: "bg-gray-100 text-gray-700",
  review: "bg-blue-100 text-blue-700",
  approved: "bg-green-100 text-green-700",
  archived: "bg-gray-100 text-gray-500",
};

const TABS = [
  { id: "preview", label: "tabs.preview", icon: FileTextIcon },
  { id: "analysis", label: "tabs.analysis", icon: Sparkles },
  { id: "versions", label: "tabs.versions", icon: History },
  { id: "studio", label: "tabs.studio", icon: FileSignature },
] as const;

export default function DocumentDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = params.id as string;
  const [activeTab, setActiveTab] = React.useState("preview");
  const { t } = useTranslation("documents");

  const document = apiClient.documents.getById.useQuery(id, { staleTime: 30_000 });
  const quality = apiClient.drafting.quality.useQuery({ draftId: id }, { enabled: !!id, staleTime: 30_000 });
  const evidence = apiClient.drafting.listEvidence.useQuery({ draftId: id }, { enabled: !!id, staleTime: 30_000 });
  const citations = apiClient.drafting.listCitations?.useQuery?.({ draftId: id }, { enabled: !!id, staleTime: 30_000 }) ?? { data: undefined, isLoading: false };

  const loading = document.isLoading;
  const failed = document.isError;

  if (loading) {
    return (
      <>
        <div className="space-y-6 p-4 lg:p-6">
          <div className="flex items-center gap-4">
            <Skeleton className="h-8 w-48" />
            <Skeleton className="h-4 w-64" />
          </div>
          <Tabs defaultValue="preview" className="w-full">
            <TabsList className="grid w-full grid-cols-4">
              {TABS.map(tab => <TabsTrigger key={tab.id} value={tab.id}>{t(tab.label)}</TabsTrigger>)}
            </TabsList>
            <TabsContent value="preview"><div className="p-4 space-y-4">{Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-20 w-full" />)}</div></TabsContent>
          </Tabs>
        </div>
      </>
    );
  }

  if (failed || !document.data) {
    return (
      <>
        <div className="space-y-6 p-4 lg:p-6">
          <div className="text-center py-12">
            <FileText className="size-12 mx-auto text-destructive" />
            <h2 className="mt-4 text-xl font-semibold">{t("errors.notFoundTitle")}</h2>
            <p className="mt-2 text-muted-foreground">{t("errors.notFoundDescription")}</p>
            <Button asChild className="mt-4"><Link href="/legai/documents">{t("errors.backToDocuments")}</Link></Button>
          </div>
        </div>
      </>
    );
  }

  const doc = document.data;

  return (
    <>
      <div className="space-y-6">
        <PageHeader
          title={doc.title}
          description={
            <>
              <Badge variant="secondary" className="mr-2">{doc.docType}</Badge>
              <Badge variant="outline" className={cn(STATUS_COLORS[doc.status])}>{t(`status.${STATUS_LABELS[doc.status] ?? doc.status}`)}</Badge>
              <span className="mx-2">·</span>
              <span className="text-sm text-muted-foreground">v{doc.version}</span>
            </>
          }
          actions={
            <>
              <Button asChild variant="outline" size="sm"><Link href={`/legai/documents/${id}/studio`}>{t("actions.openStudio")}</Link></Button>
            </>
          }
        />

        <div className="grid gap-4 lg:grid-cols-4">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{t("labels.status")}</CardTitle>
            </CardHeader>
            <CardContent>
              <Badge variant="outline" className={cn(STATUS_COLORS[doc.status])}>{t(`status.${STATUS_LABELS[doc.status] ?? doc.status}`)}</Badge>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{t("labels.type")}</CardTitle>
            </CardHeader>
            <CardContent>
              <Badge variant="secondary">{doc.docType}</Badge>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{t("labels.version")}</CardTitle>
            </CardHeader>
            <CardContent>
              <span className="text-sm font-medium">v{doc.version}</span>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{t("labels.updated")}</CardTitle>
            </CardHeader>
            <CardContent>
              <span className="text-sm text-muted-foreground">{formatDate(doc.updatedAt)}</span>
            </CardContent>
          </Card>
        </div>

        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-4">
            {TABS.map(tab => (
              <TabsTrigger key={tab.id} value={tab.id} className="gap-2">
                <tab.icon className="size-3.5" /> {t(tab.label)}
              </TabsTrigger>
            ))}
          </TabsList>

          <TabsContent value="preview" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <FileText className="size-4" /> {t("tabs.documentContent")}
                </CardTitle>
              </CardHeader>
              <CardContent className="prose max-w-none">
                <pre className="whitespace-pre-wrap text-sm bg-muted/50 p-4 rounded-md">{doc.content || t("placeholders.noContent")}</pre>
              </CardContent>
            </Card>

            {doc.tags && doc.tags.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Search className="size-4" /> {t("labels.tags")}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2">
                    {doc.tags.map((tag: string) => (
                      <Badge key={tag} variant="secondary">{tag}</Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>
              )}

              {doc.parties && (
                <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Users className="size-4" /> {t("labels.parties")}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <dl className="grid gap-2 sm:grid-cols-2 text-sm">
                    {Object.entries(doc.parties).map(([key, value]) => (
                      <div key={key}><dt className="text-muted-foreground capitalize">{key}</dt><dd>{value as string}</dd></div>
                    ))}
                  </dl>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          <TabsContent value="analysis" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="size-4" /> {t("analysis.title")}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {quality.isLoading ? (
                  <Skeleton className="h-40 w-full" />
                ) : quality.data ? (
                  <div className="space-y-4">
                    <div className="grid gap-4 sm:grid-cols-3">
                      <StatCard label={t("analysis.qualityScore")} value={`${quality.data.qualityScore}%`} icon={Star} />
                      <StatCard label={t("analysis.citations")} value={`${quality.data.citations.verified}/${quality.data.citations.total} verified`} icon={FileText} />
                      <StatCard label={t("analysis.evidenceSources")} value={quality.data.evidence.count.toString()} icon={Search} />
                    </div>
                    {quality.data.unsupported.length > 0 && (
                      <div>
                        <h4 className="text-sm font-medium text-destructive mb-2">{t("analysis.unsupportedAssertions")}</h4>
                        <ul className="space-y-2">
                          {quality.data.unsupported.map((u: { sentence: string; rationale: string }, i: number) => (
                            <li key={i} className="text-sm text-destructive/80 p-2 rounded bg-destructive/5">
                              {u.sentence} — <em>{u.rationale}</em>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                    <p className="text-xs text-muted-foreground">{quality.data.disclaimer}</p>
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">{t("analysis.runQualityAnalysis")}</p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <FileText className="size-4" /> {t("analysis.citationsTab")}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {citations.isLoading ? (
                  <Skeleton className="h-20 w-full" />
                ) : citations.data && citations.data.length > 0 ? (
                  <div className="space-y-2">
                    {citations.data.map((c: { id: string; displayText: string; status: string; confidence?: number | null }) => (
                      <div key={c.id} className="p-3 rounded-md border bg-card/40">
                        <p className="font-medium text-sm">{c.displayText}</p>
                        <p className="text-xs text-muted-foreground">
                          {t("analysis.citationStatus", { status: c.status, confidence: Math.round((c.confidence ?? 0) * 100) })}
                        </p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">{t("analysis.noCitations")}</p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Search className="size-4" /> {t("analysis.evidenceSourcesTab")}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {evidence.isLoading ? (
                  <Skeleton className="h-20 w-full" />
                ) : evidence.data && evidence.data.length > 0 ? (
                  <div className="space-y-2">
                    {evidence.data.map((e: { id: string; title: string; citation: string; relevance?: number | null }) => (
                      <div key={e.id} className="p-3 rounded-md border bg-card/40">
                        <p className="font-medium text-sm">{e.title}</p>
                        <p className="text-xs text-muted-foreground">
                          {t("analysis.evidenceRelevance", { citation: e.citation, relevance: Math.round((e.relevance ?? 0) * 100) })}
                        </p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">{t("analysis.noEvidenceSources")}</p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="versions" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <History className="size-4" /> {t("versions.title")}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">{t("versions.description", { version: doc.version })}</p>
                <div className="mt-4 space-y-2">
                  <div className="p-3 rounded-md border bg-card/40">
                    <p className="font-medium text-sm">{t("versions.currentVersion", { version: doc.version })}</p>
                    <p className="text-xs text-muted-foreground">{t("versions.updated")} {formatDate(doc.updatedAt)}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="studio" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <FileSignature className="size-4" /> {t("studio.title")}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">{t("studio.description")}</p>
                <Button asChild className="mt-4 gap-2"><Link href={`/legai/documents/${id}/studio`}><FileSignature className="size-4" /> {t("studio.openStudio")}</Link></Button>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </>
  );
}

function StatCard({ label, value, icon: Icon }: { label: string; value: string; icon: React.ComponentType<{ className?: string }> }) {
  return (
    <Card>
      <CardContent className="flex items-center gap-3 p-4">
        <div className="rounded-md bg-primary/10 p-2 text-primary"><Icon className="size-4" /></div>
        <div>
          <p className="text-xs text-muted-foreground">{label}</p>
          <p className="text-2xl font-bold tabular-nums">{value}</p>
        </div>
      </CardContent>
    </Card>
  );
}

function Star({ className }: { className?: string }) {
  return <svg className={className} fill="currentColor" viewBox="0 0 24 24"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" /></svg>;
}

function Users({ className }: { className?: string }) {
  return <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" /></svg>;
}
