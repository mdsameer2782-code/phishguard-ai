"use client";

import { useEffect, useState, useCallback } from "react";
import { api, formatDate } from "@/lib/api";

interface Report {
  id: number;
  check_id: number;
  domain: string;
  original_verdict: string;
  report_type: string;
  reason: string | null;
  status: string;
  created_at: string;
}

const statuses = [
  "pending",
  "reviewed",
  "resolved",
  "dismissed",
];

const PAGE_SIZE = 25;

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [page, setPage] = useState(0);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);

    try {
      setReports(await api<Report[]>(
        `reports?limit=${PAGE_SIZE}&offset=${page * PAGE_SIZE}`
      ));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    let active = true;

    api<Report[]>(`reports?limit=${PAGE_SIZE}&offset=${page * PAGE_SIZE}`)
      .then((result) => {
        if (!active) return;
        setReports(result);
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
  }, [page]);

  async function reviewSample(report: Report) {
    const url = window.prompt(
      "Enter the independently verified URL without sensitive information:",
      `https://${report.domain}/`
    );

    if (!url) return;

    const label = window.prompt(
      "Verified classification: 0 = benign, 1 = phishing"
    );

    if (label !== "0" && label !== "1") return;

    const note = window.prompt(
      "Describe the evidence supporting this classification."
    );

    if (!note || note.trim().length < 10) {
      setError("Provide a meaningful verification note.");
      return;
    }

    if (!window.confirm(
      "Confirm that this URL is independently verified and contains no sensitive information."
    )) return;

    setBusy(report.id);
    setError("");
    setMessage("");

    try {
      await api(`reports/${report.id}/training-review`, {
        method: "POST",
        body: JSON.stringify({
          url,
          label: Number(label),
          review_note: note.trim(),
        }),
      });

      setMessage("Verified training sample saved.");
      await load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(null);
    }
  }

  async function updateStatus(id: number, status: string) {
    setBusy(id);
    setError("");
    setMessage("");

    try {
      await api(`reports/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });

      setMessage(`Report #${id} updated successfully.`);
      await load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(null);
    }
  }

  return (
    <>
      <h1 className="page-title">Staff Reports</h1>

      <p className="subtitle">
        Review disputed detections and manage reported security incidents.
      </p>

      <div className="toolbar">
        <button onClick={load}>Refresh reports</button>
      </div>

      {error && <div className="error">{error}</div>}
      {message && <div className="success-message">{message}</div>}

      <div className="panel">
        <h2>Submitted Reports</h2>

        {loading ? (
          <p>Loading reports...</p>
        ) : reports.length === 0 ? (
          <p>No reports submitted.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Report ID</th>
                  <th>Check ID</th>
                  <th>Domain</th>
                  <th>Original Verdict</th>
                  <th>Report Type</th>
                  <th>Reason</th>
                  <th>Submitted</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {reports.map((report) => (
                  <tr key={report.id}>
                    <td>#{report.id}</td>
                    <td>#{report.check_id}</td>
                    <td><strong>{report.domain}</strong></td>

                    <td>
                      <span className={`tag ${
                        report.original_verdict === "phishing"
                          ? "danger" : "safe"
                      }`}>
                        {report.original_verdict}
                      </span>
                    </td>

                    <td>{report.report_type.replaceAll("_", " ")}</td>
                    <td>{report.reason ?? "-"}</td>
                    <td>{formatDate(report.created_at)}</td>

                    <td>
                      <select
                        value={report.status}
                        disabled={busy === report.id}
                        onChange={(e) =>
                          updateStatus(report.id, e.target.value)
                        }
                      >
                        {statuses.map((status) => (
                          <option key={status} value={status}>
                            {status}
                          </option>
                        ))}
                      </select>

                      <button
                        disabled={busy === report.id}
                        onClick={() => reviewSample(report)}
                      >
                        Review for training
                      </button>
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
            disabled={reports.length < PAGE_SIZE || loading}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </button>
        </div>
      </div>
    </>
  );
}
