import { DatasetTrainer } from "@/components/legai/DatasetTrainer";

export default function TrainPage() {
  return (
    <div className="container mx-auto p-6">
      <h1 className="text-3xl font-bold mb-2">Dataset Training</h1>
      <p className="text-muted-foreground mb-6">
        Upload, review, and train on legal datasets.
      </p>
      <DatasetTrainer />
    </div>
  );
}
