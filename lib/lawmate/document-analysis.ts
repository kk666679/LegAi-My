export interface AnalyzedDocument {
  provenance: {
    source: string;
    method: string;
    hitlLevel: number;
    hitlLabel: string;
    confidence: number;
    note: string;
  };
}
