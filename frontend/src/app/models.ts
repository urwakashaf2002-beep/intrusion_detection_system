export type DType = 'binary' | 'integer' | 'decimal' | 'categorical';

export interface FeatureDef {
  name: string;
  label: string;
  group: string;
  dtype: DType;
  unit: string;
  min: number;
  max: number;
  allowed: number[] | null;
  observed: [number, number];
  typical: [number, number];
  description: string;
  range_text: string;
}

export interface Schema {
  feature_count: number;
  csv_columns: number;
  removed_columns: { name: string; dtype: string; reason: string }[];
  groups: Record<string, string>;
  features: FeatureDef[];
}

export interface BinaryRow {
  model: string; family: 'paper' | 'new';
  accuracy: number; precision: number; recall: number; f1: number; roc_auc: number;
  train_s: number; latency_us: number;
}

export interface MultiRow {
  model: string; family: 'paper' | 'new';
  accuracy: number; precision_macro: number; recall_macro: number;
  f1_macro: number; f1_weighted: number; train_s: number; latency_us: number;
}

export interface Metrics {
  dataset: {
    file: string; rows: number; csv_columns: number; features: number;
    train_rows: number; test_rows: number; split: string;
    label_counts: Record<string, number>; class_counts: Record<string, number>;
  };
  paper_reported: { best_model: string; accuracy: number; note: string };
  binary: { results: BinaryRow[]; deployed: string; confusion_matrix: number[][] };
  multiclass: {
    results: MultiRow[]; deployed: string; classes: string[];
    per_class: { class: string; precision: number; recall: number; f1: number; support: number }[];
  };
  feature_importance: { feature: string; importance: number }[];
}

export interface SeverityRow {
  attack_type: string; cvss_vector: string | null; cvss: number; rating: string;
  technique: string; technique_name: string; tactic: string; reason: string; actions: string[];
}

export interface Sample { name: string; true_label: number; values: Record<string, number> }

export interface Health {
  status: string; features: number; model_version: string;
  binary_model: string; multiclass_model: string; trained_on: string;
}

export interface PredictResponse {
  prediction: number;
  prediction_label: string;
  probabilities: number[];
  attack_type: string;
  attack_type_probabilities: { type: string; probability: number }[];
  severity: {
    cvss: number; rating: string; vector: string | null; technique: string;
    technique_name: string; tactic: string; reason: string;
  };
  risk: {
    risk_score: number; expected_cvss: number; likely_attack: string;
    priority: { code: string; label: string; sla: string };
  };
  actions: string[];
  explanation: { feature: string; label: string; value: number; contribution: number; direction: string }[];
  warnings: { field: string; value: number; message: string }[];
  models: { binary: string; multiclass: string };
  disclaimer: string;
}

export interface AlertItem {
  id: number; time: string; source: string; type: string;
  risk: number; priority: string; label: string; verdict: number;
}
