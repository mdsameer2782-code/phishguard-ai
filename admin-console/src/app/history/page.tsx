"use client";

import { useEffect, useState, useCallback } from "react";
import { api, formatDate, percentage } from "@/lib/api";

interface Prediction {
  id: number;
  user: string | null;
  url: string;
  domain: string;
  verdict: string;
  phishing_score: number | null;
  reasons: string[];
  decision_source: string;
  model_version: string | null;
  created_at: string;
}

const PAGE_SIZE = 25;

export default function HistoryPage() {
  const [records, setRecords] = useState<Prediction[]>([]);
  const [verdict, setVerdict] = useState("");
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const query = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(page * PAGE_SIZE),
      });

      if (verdict) query.set("verdict", verdict);

      setRecords(
        await api<Prediction[]>(`history?${query}`)
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }, [page, verdict]);

  useEffect(() => {
    let active = true;

    const query = new URLSearchParams({
      limit: String(PAGE_SIZE),
      offset: String(page * PAGE_SIZE),
    });

    if (verdict) query.set("verdict", verdict);

    api<Prediction[]>(`history?${query}`)
      .then((result) => {
        if (!active) return;
        setRecords(result);
        setError("");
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
  }, [page, verdict]);

  return (
    <>
      <h1 className="page-title">Prediction History</h1>

      <p className="subtitle">
        Review recorded URL checks and explainable security decisions.
      </p>

      <div className="toolbar">
        <select
          value={verdict}
          onChange={(e) => {
            setVerdict(e.target.value);
            setPage(0);
          }}
        >
          <option value="">All verdicts</option>
          <option value="benign">Benign</option>
          <option value="phishing">Phishing</option>
        </select>

        <button onClick={load}>Refresh history</button>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="panel">
        <h2>Recorded URL Checks</h2>

        {loading ? (
          <p>Loading predictions...</p>
        ) : records.length === 0 ? (
          <p>No matching predictions found.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Timestamp</th>
                  <th>User</th>
                  <th>Domain / URL</th>
                  <th>Verdict</th>
                  <th>Risk Score</th>
                  <th>Source</th>
                  <th>Reasons</th>
                </tr>
              </thead>

              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td>#{record.id}</td>
                    <td>{formatDate(record.created_at)}</td>
                    <td>{record.user ?? "Anonymous"}</td>

                    <td>
                      <strong>{record.domain}</strong>
                      <div className="muted">{record.url}</div>
                    </td>

                    <td>
                      <span className={`tag ${
                        record.verdict === "phishing"
                          ? "danger" : "safe"
                      }`}>
                        {record.verdict}
                      </span>
                    </td>

                    <td>{percentage(record.phishing_score)}</td>

                    <td>
                      {record.decision_source}
                      <div className="muted">
                        {record.model_version ?? "Policy decision"}
                      </div>
                    </td>

                    <td>
                      <ul className="reason-list">
                        {record.reasons.map((reason, i) => (
                          <li key={i}>{reason}</li>
                        ))}
                      </ul>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="pagination">
          <button
            disabled={page === 0 || loading}
            onClick={() => setPage((p) => p - 1)}
          >
            Previous
          </button>

          <span>Page {page + 1}</span>

          <button
            disabled={records.length < PAGE_SIZE || loading}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </button>
        </div>
      </div>
    </>
  );
}
