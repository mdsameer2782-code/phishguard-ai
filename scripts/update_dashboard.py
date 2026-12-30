from pathlib import Path

backend = Path("backend/app/api/admin.py")
source = backend.read_text(encoding="utf-8-sig")

if '"top_flagged_domains":' not in source:
    anchor = '    return {\n        "total_checks": total,'

    replacement = '''    flagged_count = func.count(URLCheck.id)

    flagged_domains = db.execute(
        select(URLCheck.domain, flagged_count.label("count"))
        .where(URLCheck.verdict == "phishing")
        .group_by(URLCheck.domain)
        .order_by(flagged_count.desc(), URLCheck.domain.asc())
        .limit(10)
    ).all()

    return {
        "top_flagged_domains": [
            {"domain": domain, "count": count}
            for domain, count in flagged_domains
        ],
        "total_checks": total,'''

    assert anchor in source, "Dashboard anchor not found"

    source = source.replace(anchor, replacement, 1)
    backend.write_text(source, encoding="utf-8")

frontend = Path("admin-console/src/app/page.tsx")
source = frontend.read_text(encoding="utf-8-sig")

if "top_flagged_domains:" not in source:
    anchor = "  active_model: string | null;"

    assert anchor in source

    source = source.replace(
        anchor,
        anchor + """
  top_flagged_domains: {
    domain: string;
    count: number;
  }[];
""",
        1,
    )

if "<h2>Top Flagged Domains</h2>" not in source:
    anchor = '''        <div className="panel">
          <h2>Active Detection Model</h2>'''

    replacement = '''        <div className="panel">
          <h2>Top Flagged Domains</h2>
          <p className="subtitle">
            Domains with the most phishing verdicts.
            These are detections, not confirmed malicious sites.
          </p>

          {data.top_flagged_domains.length === 0 ? (
            <p>No flagged domains recorded yet.</p>
          ) : (
            <table style={{ width: "100%" }}>
              <thead>
                <tr>
                  <th style={{ textAlign: "left" }}>Domain</th>
                  <th style={{ textAlign: "right" }}>Detections</th>
                </tr>
              </thead>
              <tbody>
                {data.top_flagged_domains.map((item) => (
                  <tr key={item.domain}>
                    <td>{item.domain}</td>
                    <td style={{ textAlign: "right" }}>
                      {item.count}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="panel">
          <h2>Active Detection Model</h2>'''

    assert anchor in source, "Frontend anchor not found"

    source = source.replace(anchor, replacement, 1)

frontend.write_text(source, encoding="utf-8")

print("Backend and frontend dashboard updated successfully.")
