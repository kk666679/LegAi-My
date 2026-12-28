"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { DocumentCreationForm, type DocumentCreationFormValues } from "@/components/documents/creation/document-creation-form";
import { DocumentCreationPreview } from "@/components/documents/creation/document-creation-preview";
import { DocumentTemplateSelector } from "@/components/documents/creation/document-template-selector";
import { DocumentTypeSelector } from "@/components/documents/creation/document-type-selector";
import type { DocumentTemplate } from "@/components/documents/types";
import { DocumentDropzone } from "@/components/documents/upload/document-dropzone";
import { useDocumentMutations, type CreateDocumentInput } from "@/hooks/useDocuments";
import { toast } from "sonner";
import { useTranslation } from "@/i18n/hooks/use-translation";

const DOC_TYPE_BY_ID: Record<string, CreateDocumentInput["docType"]> = {
  contract: "CONTRACT",
  letter: "LETTER",
  memo: "MEMORANDUM",
  opinion: "OTHER",
};

export function NewDocumentPage() {
  const router = useRouter();
  const { t } = useTranslation("documents");
  const docMutations = useDocumentMutations();
  const [isPending, startTransition] = React.useTransition();
  const [tab, setTab] = React.useState<"type" | "template" | "upload">("type");
  const [typeId, setTypeId] = React.useState("contract");
  const [templateId, setTemplateId] = React.useState<string>("");
  const [files, setFiles] = React.useState<File[]>([]);
  const [values, setValues] = React.useState<DocumentCreationFormValues>({
    name: "", description: "", category: "", jurisdiction: "Malaysia", language: "English",
  });
  const [templates] = React.useState<DocumentTemplate[]>([]);

  const handleCreate = () => {
    if (!values.name.trim()) { toast.error(t("toasts.nameRequired")); return; }
    startTransition(async () => {
      try {
        const created = await docMutations.create({
          title: values.name.trim(),
          content: values.description?.trim() || t("documents.newDocument"),
          docType: DOC_TYPE_BY_ID[typeId] ?? "OTHER",
          ...(values.jurisdiction ? { jurisdiction: values.jurisdiction } : {}),
        });
        toast.success(t("toasts.documentCreated"));
        router.push(`/legai/documents/${created.id}/preview`);
      } catch (err) {
        toast.error(err instanceof Error ? err.message : t("toasts.failedToCreateDocument"));
      }
    });
  };

  const handleUpload = () => {
    if (files.length === 0) { toast.error(t("toasts.chooseAtLeastOneFile")); return; }
    toast.error(t("toasts.selectMatterBeforeUploading"));
    router.push("/legai/matters");
  };

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-border/60 px-4 py-3">
        <p className="text-[11px] uppercase tracking-wide text-muted-foreground">{t("badge.new")}</p>
        <h1 className="text-lg font-semibold">{t("heading.createDocument")}</h1>
      </header>
      <div className="mx-auto w-full max-w-5xl space-y-6 p-6">
        <Tabs value={tab} onValueChange={(v) => setTab(v as typeof tab)}>
          <TabsList>
            <TabsTrigger value="type">{t("tabs.chooseType")}</TabsTrigger>
            <TabsTrigger value="template">{t("tabs.useTemplate")}</TabsTrigger>
            <TabsTrigger value="upload">{t("tabs.upload")}</TabsTrigger>
          </TabsList>
          <TabsContent value="type" className="mt-4"><DocumentTypeSelector value={typeId} onChange={setTypeId} /></TabsContent>
          <TabsContent value="template" className="mt-4">
            <DocumentTemplateSelector
              templates={templates}
              onSelect={(t) => { setTemplateId(t.id); setValues((v) => ({ ...v, name: v.name || t.name })); }}
            />
          </TabsContent>
          <TabsContent value="upload" className="mt-4">
            <DocumentDropzone onFiles={setFiles} disabled={isPending} />
          </TabsContent>
        </Tabs>

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <Card className="p-4">
            <DocumentCreationForm value={values} onChange={setValues} />
          </Card>
          <DocumentCreationPreview values={values} typeLabel={typeId} templateLabel={templates.find((t) => t.id === templateId)?.name} />
        </div>

        <div className="flex gap-2">
          <Button
            onClick={tab === "upload" ? handleUpload : handleCreate}
            disabled={isPending || (tab === "upload" ? files.length === 0 : !values.name.trim())}
          >
            {isPending ? t("button.saving") : tab === "upload" ? t("button.uploadFiles") : t("button.createDocument")}
          </Button>
          <Button variant="ghost" onClick={() => router.push("/legai/documents")}>{t("button.cancel")}</Button>
        </div>
      </div>
    </div>
  );
}
