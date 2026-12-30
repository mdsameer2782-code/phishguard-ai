"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";

interface Dashboard {
  total_checks: number;
  phishing_checks: number;
  benign_checks: number;
  pending_reports: number;
  allowlist_count: number;
  blocklist_count: number;
  active_model: string | null;
}

export default function DashboardPage() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");

  async function load() {
    setError("");

    try {
      setData(await api<Dashboard>("dashboard"));
    } catch (err) {
      setError((err as Error).message);
    }
  }

  useEffect(() => {
    let active = true;

    api<Dashboard>("dashboard")
      .then((result) => {
        if (!active) return;
        setData(result);
        setError("");
      })
      .catch((err) => {
        if (!active) return;
        setError((err as Error).message);
      });

    return () => {
      active = false;
    };
  }, []);

  const stats = data
    ? [
        ["Total URL Checks", data.total_checks],
        ["Phishing Detected", data.phishing_checks],
        ["Benign URLs", data.benign_checks],
        ["Pending Reports", data.pending_reports],
        ["Allow-listed Domains", data.allowlist_count],
        ["Block-listed Domains", data.blocklist_count],
      ]
    : [];

  return (
    <>
      <h1 className="page-title">Security Dashboard</h1>

      <p className="subtitle">
        Monitor phishing detection activity and security policies.
      </p>

      <div className="toolbar">
        <button onClick={load}>Refresh dashboard</button>
      </div>

      {error && <div className="error">{error}</div>}

      {!data && !error && <p>Loading dashboard...</p>}

      {data && (
        <>
          <div className="stats-grid">
            {stats.map(([label, value]) => (
              <div className="stat-card" key={label}>
                <div className="stat-label">{label}</div>
                <div className="stat-value">{value}</div>
              </div>
            ))}
          </div>

          <div className="panel">
            <h2>Detection Distribution</h2>

            {data.total_checks === 0 ? (
              <p>No predictions recorded yet.</p>
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={[
                      {
                        name: "Benign",
                        value: data.benign_checks,
                      },
                      {
                        name: "Phishing",
                        value: data.phishing_checks,
                      },
                    ]}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={65}
                    outerRadius={105}
                    paddingAngle={3}
                  >
                    <Cell fill="#16a34a" />
                    <Cell fill="#dc2626" />
                  </Pie>

                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>

          <div className="panel">
            <h2>Active Detection Model</h2>
            <p>Model version: {data.active_model ?? "Unavailable"}</p>
          </div>
        </>
      )}
    </>
  );
}
