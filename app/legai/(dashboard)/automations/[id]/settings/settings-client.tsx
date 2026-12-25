"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger } from "@/components/ui/alert-dialog";
import { toast } from "sonner";

export function WorkflowSettingsPage({ id }: { id: string }) {
  const router = useRouter();
  const [name, setName] = React.useState(`Workflow ${id.slice(-6)}`);
  const [description, setDescription] = React.useState("");
  const [status, setStatus] = React.useState<"draft" | "active" | "paused" | "archived">("draft");
  const [category, setCategory] = React.useState("");

  return (
    <div className="mx-auto w-full max-w-2xl space-y-4 p-4 lg:p-6">
      <div>
        <h2 className="text-sm font-medium">Workflow settings</h2>
        <p className="text-xs text-muted-foreground">Metadata and lifecycle for <span className="font-mono">{id}</span>.</p>
      </div>
      <Card className="space-y-4 p-4">
        <div>
          <Label htmlFor="s-name">Name</Label>
          <Input id="s-name" value={name} onChange={(e) => setName(e.target.value)} />
        </div>
        <div>
          <Label htmlFor="s-desc">Description</Label>
          <Textarea id="s-desc" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <Label>Status</Label>
            <Select value={status} onValueChange={(v) => setStatus(v as typeof status)}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="draft">Draft</SelectItem>
                <SelectItem value="active">Active</SelectItem>
                <SelectItem value="paused">Paused</SelectItem>
                <SelectItem value="archived">Archived</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div>
            <Label htmlFor="s-cat">Category</Label>
            <Input id="s-cat" value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Matters, Documents…" />
          </div>
        </div>
        <div className="flex gap-2">
          <Button onClick={() => toast.success("Settings saved (wire to API)")}>Save changes</Button>
          <Button variant="outline" onClick={() => router.push(`/legai/automations/${id}/builder`)}>Open builder</Button>
        </div>
      </Card>

      <Card className="border-destructive/40 p-4">
        <p className="text-sm font-medium text-destructive">Danger zone</p>
        <p className="mt-1 text-xs text-muted-foreground">Deleting a workflow is permanent and removes all run history.</p>
        <AlertDialog>
          <AlertDialogTrigger asChild>
            <Button variant="outline" className="mt-3 border-destructive/40 text-destructive hover:text-destructive">Delete workflow</Button>
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Delete workflow?</AlertDialogTitle>
              <AlertDialogDescription>This action cannot be undone.</AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Cancel</AlertDialogCancel>
              <AlertDialogAction className="bg-destructive text-destructive-foreground hover:bg-destructive/90" onClick={() => { toast.error("Workflow deleted (wire to API)"); router.push("/legai/automations"); }}>Delete</AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </Card>
    </div>
  );
}
