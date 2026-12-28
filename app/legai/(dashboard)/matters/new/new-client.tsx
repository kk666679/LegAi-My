"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import Link from "next/link";
import { ConflictCard, type MatterConflict } from "@/components/matters";
import { apiClient } from "@/clients";
import { useTranslation } from "@/i18n/hooks/use-translation";

const PRACTICE_AREAS: Array<{ label: string; value: string }> = [
  { label: "Corporate", value: "Corporate" },
  { label: "Commercial", value: "Commercial" },
  { label: "Employment", value: "Employment" },
  { label: "Litigation", value: "Litigation" },
  { label: "Property", value: "Property" },
  { label: "Family", value: "Family" },
  { label: "Criminal", value: "Criminal" },
  { label: "IP", value: "IP" },
  { label: "Tax", value: "Tax" },
];
const BILLING_ARRANGEMENTS: Array<{ label: string; value: string }> = [
  { label: "hourly", value: "hourly" },
  { label: "fixed", value: "fixed" },
  { label: "contingency", value: "contingency" },
  { label: "retainer", value: "retainer" },
  { label: "pro-bono", value: "pro-bono" },
];

const PRACTICE_TO_MATTER_TYPE: Record<string, string> = {
  Corporate: "CORPORATE",
  Commercial: "ADVISORY",
  Employment: "EMPLOYMENT",
  Litigation: "LITIGATION",
  Property: "CONVEYANCING",
  Family: "FAMILY",
  Criminal: "CRIMINAL",
  IP: "IP",
  Tax: "ADVISORY",
};

export function NewMatterPage() {
  const router = useRouter();
  const { t } = useTranslation("matters");
  const [name, setName] = React.useState("");
  const [clientName, setClientName] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [practiceArea, setPracticeArea] = React.useState("Corporate");
  const [billing, setBilling] = React.useState("hourly");
  const [conflict, setConflict] = React.useState<MatterConflict | null>(null);
  const [checkingConflicts, setCheckingConflicts] = React.useState(false);
  const createMatter = apiClient.matters.create.useMutation();

  const runConflictCheck = async () => {
    if (!clientName.trim()) { toast.error(t("toasts.enterClientName")); return; }
    setCheckingConflicts(true);
    try {
      setConflict({ id: "c1", query: clientName, severity: "none", matches: [] });
      toast.info(t("toasts.conflictCheckNotConnected"));
    } finally {
      setCheckingConflicts(false);
    }
  };

  const handleCreate = async () => {
    if (!name.trim()) { toast.error(t("toasts.nameRequired")); return; }
    if (conflict && conflict.severity !== "none") { toast.error(t("toasts.resolveConflicts")); return; }

    try {
      const matter = await createMatter.mutateAsync({
        title: name.trim(),
        matter_type: PRACTICE_TO_MATTER_TYPE[practiceArea] ?? "ADVISORY",
        priority: "medium",
        jurisdiction: "MY",
        description: [
          description.trim(),
          clientName.trim() ? t("matters.clientUnlinked", { client: clientName.trim() }) : "",
          t("matters.billingLabel", { billing }),
        ].filter(Boolean).join("\n") || undefined,
      }) as { id: string };
      toast.success(t("toasts.matterCreated"));
      router.push(`/legai/matters/${matter.id}/overview`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : t("toasts.failedToCreateMatter"));
    }
  };

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-border/60 px-4 py-3">
        <p className="text-[11px] uppercase tracking-wide text-muted-foreground">{t("badge.new")}</p>
        <h1 className="text-lg font-semibold">{t("heading.openAMatter")}</h1>
      </header>
      <div className="mx-auto w-full max-w-3xl space-y-6 p-6">
        <Card className="space-y-4 p-4">
          <div><Label htmlFor="m-name">{t("label.matterName")}</Label><Input id="m-name" value={name} onChange={(e) => setName(e.target.value)} placeholder={t("placeholder.matterNameExample")} /></div>
          <div>
            <Label htmlFor="m-client">{t("label.clientOptional")}</Label>
            <div className="flex gap-2">
              <Input id="m-client" value={clientName} onChange={(e) => setClientName(e.target.value)} placeholder={t("placeholder.clientExample")} />
              <Button type="button" variant="outline" disabled={checkingConflicts} onClick={runConflictCheck}>{checkingConflicts ? t("button.checking") : t("button.runConflictCheck")}</Button>
            </div>
          </div>
          <div><Label htmlFor="m-desc">{t("label.description")}</Label><Textarea id="m-desc" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} /></div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>{t("label.practiceArea")}</Label>
              <Select value={practiceArea} onValueChange={setPracticeArea}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>{PRACTICE_AREAS.map((p) => <SelectItem key={p.value} value={p.value}>{t(`practiceAreas.${p.value}`, undefined, p.label)}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div>
              <Label>{t("label.billingArrangement")}</Label>
              <Select value={billing} onValueChange={setBilling}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>{BILLING_ARRANGEMENTS.map((b) => <SelectItem key={b.value} value={b.value} className="capitalize">{t(`billingArrangements.${b.value}`, undefined, b.label)}</SelectItem>)}</SelectContent>
              </Select>
            </div>
          </div>
        </Card>

        {conflict ? (
          <section className="space-y-2">
            <h2 className="text-sm font-medium">{t("heading.conflictCheck")}</h2>
            <ConflictCard conflict={conflict} />
            {conflict.severity === "none" ? <Badge variant="secondary" className="text-[10px]">{t("badge.noConflicts")}</Badge> : null}
          </section>
        ) : null}

        <div className="flex gap-2">
          <Button onClick={handleCreate} disabled={!name.trim() || (conflict ? conflict.severity !== "none" : false)}>{t("button.openMatter")}</Button>
          <Button asChild variant="ghost"><Link href="/legai/matters">{t("button.cancel")}</Link></Button>
        </div>
      </div>
    </div>
  );
}
