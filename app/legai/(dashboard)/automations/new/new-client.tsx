"use client";
import * as React from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { DEFAULT_TEMPLATES, TemplateLibrary } from "@/components/automation";
import { toast } from "sonner";
import Link from "next/link";

export function NewWorkflowPage() {
  const router = useRouter();
  const search = useSearchParams();
  const [name, setName] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [templateId, setTemplateId] = React.useState<string | null>(search.get("template"));

  const selectedTemplate = DEFAULT_TEMPLATES.find((t) => t.id === templateId) ?? null;

  React.useEffect(() => {
    if (selectedTemplate && !name) {
      setName(selectedTemplate.name);
      setDescription(selectedTemplate.description ?? "");
    }
  }, [selectedTemplate, name]);

  const handleCreate = () => {
    if (!name.trim()) { toast.error("Name is required"); return; }
    const id = `wf-${Date.now()}`;
    toast.success("Workflow created");
    router.push(`/legai/automations/${id}/builder${templateId ? `?template=${encodeURIComponent(templateId)}` : ""}`);
  };

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-border/60 px-4 py-3">
        <p className="text-[11px] uppercase tracking-wide text-muted-foreground">New</p>
        <h1 className="text-lg font-semibold">Create a workflow</h1>
        <p className="text-xs text-muted-foreground">Name your workflow, optionally start from a template, then open the builder.</p>
      </header>
      <div className="mx-auto w-full max-w-6xl space-y-6 p-4 lg:p-6">
        <Card className="space-y-4 p-4">
          <div>
            <Label htmlFor="wf-name">Name *</Label>
            <Input id="wf-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Client intake automation" />
          </div>
          <div>
            <Label htmlFor="wf-desc">Description</Label>
            <Textarea id="wf-desc" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="What does this workflow do?" />
          </div>
          {selectedTemplate ? (
            <p className="text-xs text-muted-foreground">
              Template: <span className="font-medium text-foreground">{selectedTemplate.name}</span>
            </p>
          ) : null}
        </Card>

        <section className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-medium">Start from a template <span className="text-muted-foreground">(optional)</span></h2>
            {templateId ? (
              <Button size="sm" variant="ghost" onClick={() => setTemplateId(null)}>Clear template</Button>
            ) : null}
          </div>
          <div className="rounded-lg border border-border/60 bg-background">
            <TemplateLibrary
              templates={DEFAULT_TEMPLATES}
              onUse={(t) => {
                setTemplateId((cur) => (cur === t.id ? null : t.id));
                if (!name || name === selectedTemplate?.name) setName(t.name);
                if (!description || description === selectedTemplate?.description) setDescription(t.description ?? "");
              }}
              className="max-h-[520px]"
            />
          </div>
        </section>

        <div className="flex gap-2">
          <Button onClick={handleCreate} disabled={!name.trim()}>Create workflow</Button>
          <Button asChild variant="ghost"><Link href="/legai/automations">Cancel</Link></Button>
        </div>
      </div>
    </div>
  );
}
