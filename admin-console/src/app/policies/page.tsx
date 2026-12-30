"use client";

import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { api, formatDate } from "@/lib/api";

interface Policy {
  id: number;
  domain: string;
  policy: "allow" | "block";
  reason: string | null;
  created_at: string;
}

export default function PoliciesPage() {
  const [records, setRecords] = useState<Policy[]>([]);
  const [domain, setDomain] = useState("");
  const [policy, setPolicy] = useState<"allow" | "block">("allow");
  const [reason, setReason] = useState("");
  const [editing, setEditing] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);

    try {
      setRecords(await api<Policy[]>("policies"));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;

    api<Policy[]>("policies")
      .then((result) => {
        if (!active) return;
        setRecords(result);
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

  function reset() {
    setDomain("");
    setPolicy("allow");
    setReason("");
    setEditing(null);
  }

  async function save(e: FormEvent) {
    e.preventDefault();
    setError("");
    setMessage("");
    setBusy(true);

    try {
      await api(
        editing === null ? "policies" : `policies/${editing}`,
        {
          method: editing === null ? "POST" : "PUT",
          body: JSON.stringify({
            domain,
            policy,
            reason: reason || null,
          }),
        }
      );

      setMessage("Domain policy saved successfully.");
      reset();
      await load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function edit(record: Policy) {
    setEditing(record.id);
    setDomain(record.domain);
    setPolicy(record.policy);
    setReason(record.reason ?? "");
    setError("");
    setMessage("");
  }

  async function remove(record: Policy) {
    if (!window.confirm(`Delete policy for ${record.domain}?`)) {
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");

    try {
      await api(`policies/${record.id}`, {
        method: "DELETE",
      });

      if (editing === record.id) reset();

      setMessage("Domain policy deleted.");
      await load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className="page-title">Domain Policies</h1>

      <p className="subtitle">
        Manage trusted and blocked domains. Policies override model decisions.
      </p>

      {error && <div className="error">{error}</div>}
      {message && <div className="success-message">{message}</div>}

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">Allow-listed domains</div>
          <div className="stat-value">
            {records.filter((r) => r.policy === "allow").length}
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Block-listed domains</div>
          <div className="stat-value">
            {records.filter((r) => r.policy === "block").length}
          </div>
        </div>
      </div>

      <div className="panel">
        <h2>{editing === null ? "Add Domain Policy" : "Edit Domain Policy"}</h2>

        <form onSubmit={save} className="policy-form">
          <label>
            Domain
            <input
              required
              maxLength={253}
              placeholder="example.org"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
            />
          </label>

          <label>
            Policy type
            <select
              value={policy}
              onChange={(e) =>
                setPolicy(e.target.value as "allow" | "block")
              }
            >
              <option value="allow">Allow-list</option>
              <option value="block">Block-list</option>
            </select>
          </label>

          <label>
            Reason
            <input
              maxLength={1000}
              placeholder="Reason for this policy"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </label>

          <div className="toolbar">
            <button disabled={busy} type="submit">
              {editing === null ? "Add policy" : "Save changes"}
            </button>

            {editing !== null && (
              <button type="button" onClick={reset}>
                Cancel
              </button>
            )}
          </div>
        </form>
      </div>

      <div className="panel">
        <h2>Configured Domain Policies</h2>

        {loading ? (
          <p>Loading policies...</p>
        ) : records.length === 0 ? (
          <p>No domain policies configured.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Domain</th>
                  <th>Policy</th>
                  <th>Reason</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td><strong>{record.domain}</strong></td>

                    <td>
                      <span className={`tag ${
                        record.policy === "allow" ? "safe" : "danger"
                      }`}>
                        {record.policy}
                      </span>
                    </td>

                    <td>{record.reason ?? "-"}</td>
                    <td>{formatDate(record.created_at)}</td>

                    <td>
                      <div className="action-group">
                        <button disabled={busy} onClick={() => edit(record)}>
                          Edit
                        </button>

                        <button
                          className="delete-button"
                          disabled={busy}
                          onClick={() => remove(record)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
