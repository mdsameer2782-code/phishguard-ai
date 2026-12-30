"use client";

import { useEffect, useState } from "react";
import { api, percentage, formatDate } from "@/lib/api";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface Evaluation {
  samples: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  roc_auc: number;
  confusion_matrix: number[][];
}

interface Metrics {
  selected_model: string;
  feature_count: number;
  training_samples?: number;
  total_training_samples?: number;
  validation_samples: number;
  test_samples: number;
  held_out_test: Evaluation;
  acceptance_target_f1: number;
  acceptance_target_met: boolean;
  comparison: {
    model: string;
    feature_count: number;
    validation: Evaluation;
  }[];
}

interface ModelVersion {
  id: number;
  version: string;
  metrics: Metrics;
  threshold: number;
  is_active: boolean;
  created_at: string;
}

export default function ModelsPage() {
  const [models, setModels] = useState<ModelVersion[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError("");

    try {
      const records = await api<ModelVersion[]>("models");
      setModels(records);

      setSelectedId((previous) =>
        records.some((r) => r.id === previous)
          ? previous
          : (records.find((r) => r.is_active) ?? records[0])?.id ?? null
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;

    api<ModelVersion[]>("models")
      .then((records) => {
        if (!active) return;
        setModels(records);
        setError("");
        setSelectedId((previous) =>
          records.some((r) => r.id === previous)
            ? previous
            : (records.find((r) => r.is_active) ?? records[0])?.id ?? null
        );
      })
      .catch((err) => {
        if (!active) return;
        setError((err as Error).message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const model = models.find((r) => r.id === selectedId);
  const metrics = model?.metrics;
  const test = metrics?.held_out_test;

  const scores = test ? [
    { name: "Accuracy", value: test.accuracy * 100 },
    { name: "Precision", value: test.precision * 100 },
    { name: "Recall", value: test.recall * 100 },
    { name: "F1 Score", value: test.f1 * 100 },
    { name: "ROC AUC", value: test.roc_auc * 100 },
  ] : [];

  return (
    <>
      <h1 className="page-title">Model Metrics and Versions</h1>

      <p className="subtitle">
        Inspect model performance, evaluation results and registered versions.
      </p>

      <div className="toolbar">
        <button onClick={load}>Refresh models</button>

        {models.length > 0 && (
          <select
            value={selectedId ?? ""}
            onChange={(e) => setSelectedId(Number(e.target.value))}
          >
            {models.map((record) => (
              <option key={record.id} value={record.id}>
                Version {record.version}
                {record.is_active ? " (Active)" : ""}
              </option>
            ))}
          </select>
        )}
      </div>

      {error && <div className="error">{error}</div>}
      {loading && <p>Loading model metrics...</p>}

      {!loading && !model && <p>No registered models found.</p>}

      {model && metrics && test && (
        <>
          <div className="panel">
            <h2>Model Information</h2>

            <div className="model-details">
              <p><strong>Version:</strong> {model.version}</p>
              <p><strong>Algorithm:</strong> {metrics.selected_model ?? "Random Forest"}</p>
              <p><strong>Features:</strong> {metrics.feature_count}</p>
              <p><strong>Threshold:</strong> {model.threshold}</p>
              <p><strong>Registered:</strong> {formatDate(model.created_at)}</p>

              <p>
                <strong>Status: </strong>
                <span className={`tag ${model.is_active ? "safe" : "neutral"}`}>
                  {model.is_active ? "Active" : "Inactive"}
                </span>
              </p>
            </div>
          </div>

          <h2 className="section-title">Held-out Test Performance</h2>

          <div className="stats-grid">
            {scores.map((score) => (
              <div className="stat-card" key={score.name}>
                <div className="stat-label">{score.name}</div>
                <div className="stat-value">
                  {score.value.toFixed(2)}%
                </div>
              </div>
            ))}
          </div>

          <div className="panel">
            <h2>Acceptance Target</h2>

            <p>Required F1: {percentage(metrics.acceptance_target_f1)}</p>
            <p>Achieved F1: {percentage(test.f1)}</p>

            <span className={`tag ${
              metrics.acceptance_target_met ? "safe" : "danger"
            }`}>
              {metrics.acceptance_target_met
                ? "Acceptance target met"
                : "Acceptance target not met"}
            </span>
          </div>

          <div className="panel">
            <h2>Performance Overview</h2>

            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={scores}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis domain={[0, 100]} unit="%" />
                <Tooltip />
                <Bar
                  dataKey="value"
                  name="Performance (%)"
                  fill="#2563eb"
                  radius={[5, 5, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="panel">
            <h2>Confusion Matrix</h2>

            <div className="table-wrap">
              <table className="matrix">
                <thead>
                  <tr>
                    <th>Actual / Predicted</th>
                    <th>Benign</th>
                    <th>Phishing</th>
                  </tr>
                </thead>

                <tbody>
                  <tr>
                    <th>Benign</th>
                    <td className="matrix-correct">
                      {test.confusion_matrix[0][0].toLocaleString()}
                      <small>True Negative</small>
                    </td>
                    <td className="matrix-error">
                      {test.confusion_matrix[0][1].toLocaleString()}
                      <small>False Positive</small>
                    </td>
                  </tr>

                  <tr>
                    <th>Phishing</th>
                    <td className="matrix-error">
                      {test.confusion_matrix[1][0].toLocaleString()}
                      <small>False Negative</small>
                    </td>
                    <td className="matrix-correct">
                      {test.confusion_matrix[1][1].toLocaleString()}
                      <small>True Positive</small>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div className="panel">
            <h2>Dataset Distribution</h2>

            <div className="stats-grid">
              {[
                ["Training", metrics.training_samples ?? metrics.total_training_samples ?? "Not recorded"],
                ["Validation", metrics.validation_samples],
                ["Held-out Test", metrics.test_samples],
              ].map(([label, value]) => (
                <div className="stat-card" key={label}>
                  <div className="stat-label">{label}</div>
                  <div className="stat-value">
                    {typeof value === "number" ? value.toLocaleString() : value ?? "Not recorded"}
                  </div>
                </div>
              ))}
            </div>

            <p className="muted">
              These results describe the held-out dataset, not guaranteed
              real-world detection performance.
            </p>
          </div>

          <div className="panel">
            <h2>Model Comparison - Validation Set</h2>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Algorithm</th>
                    <th>Features</th>
                    <th>Accuracy</th>
                    <th>Precision</th>
                    <th>Recall</th>
                    <th>F1 Score</th>
                  </tr>
                </thead>

                <tbody>
                  {(metrics.comparison ?? []).map((record) => (
                    <tr key={record.model}>
                      <td>
                        {record.model}
                        {record.model === metrics.selected_model && (
                          <span className="tag safe">Selected</span>
                        )}
                      </td>
                      <td>{record.feature_count}</td>
                      <td>{percentage(record.validation.accuracy)}</td>
                      <td>{percentage(record.validation.precision)}</td>
                      <td>{percentage(record.validation.recall)}</td>
                      <td>{percentage(record.validation.f1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      <div className="panel">
        <h2>Model Version Registry</h2>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Version</th>
                <th>Threshold</th>
                <th>Status</th>
                <th>Registered</th>
              </tr>
            </thead>

            <tbody>
              {models.map((record) => (
                <tr key={record.id}>
                  <td>{record.version}</td>
                  <td>{record.threshold}</td>
                  <td>{record.is_active ? "Active" : "Inactive"}</td>
                  <td>{formatDate(record.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
