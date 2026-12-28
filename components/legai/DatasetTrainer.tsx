"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";

interface Dataset {
  id: string;
  name: string;
  type: "gold_eval" | "adversarial" | "use_case";
  size: number;
  lastTrained?: string;
}

export function DatasetTrainer() {
  const qc = useQueryClient();
  const [file, setFile] = useState<File | null>(null);

  const { data: datasets, isLoading } = useQuery<Dataset[]>({
    queryKey: ["datasets"],
    queryFn: () => fetch("/api/datasets").then((r) => r.json()),
  });

  const upload = useMutation({
    mutationFn: (formData: FormData) =>
      fetch("/api/datasets/upload", { method: "POST", body: formData }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["datasets"] }),
  });

  const train = useMutation({
    mutationFn: (datasetId: string) =>
      fetch(`/api/datasets/${datasetId}/train`, { method: "POST" }),
  });

  const handleUpload = () => {
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    upload.mutate(fd);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Input
          type="file"
          accept=".json,.jsonl,.txt"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
        <Button onClick={handleUpload} disabled={!file || upload.isPending}>
          {upload.isPending ? "Uploading..." : "Upload"}
        </Button>
      </div>

      {isLoading ? (
        <p className="text-muted-foreground">Loading datasets...</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Size</TableHead>
              <TableHead>Last Trained</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {(datasets ?? []).map((d) => (
              <TableRow key={d.id}>
                <TableCell>{d.name}</TableCell>
                <TableCell>
                  <Badge variant="secondary">{d.type}</Badge>
                </TableCell>
                <TableCell>{d.size}</TableCell>
                <TableCell>{d.lastTrained ?? "—"}</TableCell>
                <TableCell>
                  <Button
                    size="sm"
                    onClick={() => train.mutate(d.id)}
                    disabled={train.isPending}
                  >
                    {train.isPending ? "Training..." : "Train"}
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}
