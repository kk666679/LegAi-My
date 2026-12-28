"use client";

import * as React from "react";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { apiClient, type RouterOutputs } from "@/clients";
import { useTranslation } from "@/i18n/hooks/use-translation";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { MatterDeadlines, type MatterDeadline } from "@/components/matters";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

type MatterListPage = RouterOutputs["matters"]["list"];
type MatterRecord = MatterListPage["matters"][number];

export function AllDeadlinesPage() {
  const [dialogOpen, setDialogOpen] = React.useState(false);
  const [matterId, setMatterId] = React.useState("");
  const [title, setTitle] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [dueDate, setDueDate] = React.useState("");
  const { t } = useTranslation("matters");
  const mattersQuery = apiClient.matters.list.useInfiniteQuery(
    { limit: 100 },
    { getNextPageParam: (lastPage: MatterListPage) => lastPage.nextCursor },
  );
  const addEvent = apiClient.matters.addEvent.useMutation();
  const updateMatter = apiClient.matters.update.useMutation();
  const utils = apiClient.useUtils();

  React.useEffect(() => {
    if (mattersQuery.hasNextPage && !mattersQuery.isFetchingNextPage) {
      void mattersQuery.fetchNextPage();
    }
  }, [mattersQuery.fetchNextPage, mattersQuery.hasNextPage, mattersQuery.isFetchingNextPage]);

  const pages = mattersQuery.data?.pages as MatterListPage[] | undefined;
  const matters: MatterRecord[] = pages?.flatMap((page) => page.matters) ?? [];
  const deadlines: MatterDeadline[] = matters.flatMap((matter) => {
    if (!matter.deadlineAt) return [];
    return [{
      id: matter.id,
      matterId: matter.id,
      title: `${t("deadlines.titlePrefix", { number: matter.matterNumber, title: matter.title })}`,
      kind: "deadline",
      dueAt: new Date(matter.deadlineAt).toISOString(),
      completed: false,
    }];
  });
  const selectedMatter = matters.find((matter: MatterRecord) => matter.id === matterId);
  const isSaving = addEvent.isPending || updateMatter.isPending;

  const resetForm = () => {
    setMatterId("");
    setTitle("");
    setDescription("");
    setDueDate("");
  };

  const submitDeadline = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!matterId || !title.trim() || !dueDate || isSaving) return;

    const eventDate = new Date(`${dueDate}T09:00:00`).toISOString();
    try {
      await addEvent.mutateAsync({
        matterId,
        event_type: "deadline",
        title: title.trim(),
        description: description.trim() || undefined,
        event_date: eventDate,
      });
    } catch (error) {
      toast.error(t("toasts.couldNotAddDeadline"), {
        description: error instanceof Error ? error.message : t("toasts.pleaseTryAgain"),
      });
      return;
    }

    try {
      await updateMatter.mutateAsync({ id: matterId, deadline_at: eventDate });
    } catch (error) {
      toast.error(t("toasts.deadlineEventCreatedButDateFailed"), {
        description: error instanceof Error ? error.message : t("toasts.refreshAndTryAgain"),
      });
      setDialogOpen(false);
      resetForm();
      void Promise.all([
        utils.matters.list.invalidate(),
        utils.matters.getTimeline.invalidate({ matterId }),
      ]).catch((refreshError: unknown) => {
        toast.error(t("toasts.deadlineDataCouldNotRefresh"), {
          description: refreshError instanceof Error ? refreshError.message : t("toasts.refreshToSeeLatestData"),
        });
      });
      return;
    }

    setDialogOpen(false);
    resetForm();
    toast.success(t("toasts.deadlineAdded"));
    try {
      await Promise.all([
        utils.matters.list.invalidate(),
        utils.matters.getTimeline.invalidate({ matterId }),
      ]);
    } catch (error) {
      toast.error(t("toasts.deadlineAddedButDataCouldNotRefresh"), {
        description: error instanceof Error ? error.message : t("toasts.refreshToSeeIt"),
      });
    }
  };

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-border/60 px-4 py-3">
        <div className="flex items-center justify-between gap-4">
          <div>
            <h1 className="text-lg font-semibold">{t("deadlines.title")}</h1>
            <p className="text-xs text-muted-foreground">
              {t("deadlines.description")}
            </p>
          </div>
          <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
            <Button size="sm" className="gap-1.5" onClick={() => setDialogOpen(true)}>
              <Plus className="size-3.5" /> {t("deadlines.addDeadline")}
            </Button>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>{t("deadlines.dialogTitle")}</DialogTitle>
                <DialogDescription>
                  {t("deadlines.dialogDescription")}
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={submitDeadline} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="deadline-matter">{t("label.matter")}</Label>
                  <Select value={matterId} onValueChange={setMatterId}>
                    <SelectTrigger id="deadline-matter">
                      <SelectValue placeholder={mattersQuery.isLoading ? t("deadlines.loadingMatters") : t("deadlines.selectMatter")} />
                    </SelectTrigger>
                    <SelectContent>
                      {matters.map((matter: MatterRecord) => (
                        <SelectItem key={matter.id} value={matter.id}>
                          {matter.matterNumber} · {matter.title}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {mattersQuery.isError ? (
                    <p role="alert" className="text-sm text-destructive">
                      {t("deadlines.couldNotLoadMatters")}: {mattersQuery.error.message}
                    </p>
                  ) : null}
                  {selectedMatter?.deadlineAt ? (
                    <p className="text-xs text-muted-foreground">
                      {t("deadlines.currentDeadline")}: {new Date(selectedMatter.deadlineAt).toLocaleDateString()}
                    </p>
                  ) : null}
                </div>
                <div className="space-y-2">
                  <Label htmlFor="deadline-title">{t("label.deadlineTitle")}</Label>
                  <Input
                    id="deadline-title"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    required
                    maxLength={500}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="deadline-date">{t("label.dueDate")}</Label>
                  <Input
                    id="deadline-date"
                    type="date"
                    value={dueDate}
                    onChange={(event) => setDueDate(event.target.value)}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="deadline-description">{t("label.notesOptional")}</Label>
                  <Textarea
                    id="deadline-description"
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    rows={3}
                  />
                </div>
                <DialogFooter>
                  <Button type="button" variant="outline" onClick={() => setDialogOpen(false)} disabled={isSaving}>
                    {t("button.cancel")}
                  </Button>
                  <Button type="submit" disabled={isSaving || !matterId || !title.trim() || !dueDate || mattersQuery.isError}>
                    {isSaving ? t("button.saving") : t("deadlines.addDeadline")}
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        </div>
        {mattersQuery.isError ? (
          <p role="alert" className="mt-2 text-sm text-destructive">
            {t("deadlines.couldNotLoadDeadlineDates")}: {mattersQuery.error.message}
          </p>
        ) : null}
      </header>
      <Tabs defaultValue="upcoming" className="p-4">
        <TabsList>
          <TabsTrigger value="upcoming">{t("deadlines.tabOpen", { count: deadlines.length })}</TabsTrigger>
          <TabsTrigger value="completed">{t("deadlines.tabCompleted")}</TabsTrigger>
        </TabsList>
        <TabsContent value="upcoming" className="mt-3">
          {mattersQuery.isLoading || mattersQuery.isFetchingNextPage ? (
            <p className="text-sm text-muted-foreground">{t("deadlines.loading")}</p>
          ) : (
            <MatterDeadlines deadlines={deadlines} />
          )}
        </TabsContent>
        <TabsContent value="completed" className="mt-3">
          <p className="text-sm text-muted-foreground">
            {t("deadlines.completedUnavailable")}
          </p>
        </TabsContent>
      </Tabs>
    </div>
  );
}
