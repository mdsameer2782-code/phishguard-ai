from pathlib import Path

# Update admin proxy to support training review.

path = Path("admin-console/src/app/api/admin/[...path]/route.ts")
source = path.read_text(encoding="utf-8-sig")

source = source.replace(
    "  if (\n    !allowed.includes(path[0])",
    '''  const trainingReview =
    path.length === 3 &&
    path[0] === "reports" &&
    /^\\d+$/.test(path[1]) &&
    path[2] === "training-review" &&
    request.method === "POST";

  if (
    !trainingReview && (
    !allowed.includes(path[0])'''
)

source = source.replace(
    '(path.length === 2 && !/^\\d+$/.test(path[1]))\n  )',
    '(path.length === 2 && !/^\\d+$/.test(path[1]))\n    )\n  )'
)

path.write_text(source, encoding="utf-8")

# Add training review action to reports page.

path = Path("admin-console/src/app/reports/page.tsx")
source = path.read_text(encoding="utf-8-sig")

if "async function reviewSample" not in source:
    anchor = "  async function updateStatus("

    addition = '''  async function reviewSample(report: Report) {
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

'''

    assert anchor in source
    source = source.replace(anchor, addition + anchor)

    source = source.replace(
        "</select>\n                    </td>",
        '''</select>

                      <button
                        disabled={busy === report.id}
                        onClick={() => reviewSample(report)}
                      >
                        Review for training
                      </button>
                    </td>'''
    )

    path.write_text(source, encoding="utf-8")

print("Admin training review interface implemented.")
