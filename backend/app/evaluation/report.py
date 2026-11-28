"""Readable evaluation report.

Usage (from the backend directory):
    python -m app.evaluation.report              # print Markdown
    python -m app.evaluation.report out.md       # write to a file
"""

import sys

from app.evaluation.evaluator import LABEL_NOTICE, evaluate_all


def _metrics_table(by_category: dict, overall: dict) -> list[str]:
    lines = [
        "| Category | Total | TP | TN | FP | FN | Manual review | "
        "Precision | Recall | F1 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    rows = {**by_category, "**overall**": overall}
    for name, m in rows.items():
        has_pos = m["true_positive"] + m["false_positive"] > 0
        has_rel = m["true_positive"] + m["false_negative"] > 0
        precision = f"{m['precision']:.2f}" if has_pos else "n/a"
        recall = f"{m['recall']:.2f}" if has_rel else "n/a"
        f1 = f"{m['f1_score']:.2f}" if has_pos and has_rel else "n/a"
        lines.append(
            f"| {name} | {m['total']} | {m['true_positive']} | "
            f"{m['true_negative']} | {m['false_positive']} | "
            f"{m['false_negative']} | {m['manual_review']} | "
            f"{precision} | {recall} | {f1} |"
        )
    return lines


def render_markdown_report(reports: dict | None = None) -> str:
    reports = reports or evaluate_all()
    lines = [
        "# NAAM Evaluation Report",
        "",
        f"> **Important:** {LABEL_NOTICE}",
        "",
        "Precision, recall and F1 are computed only on pairs the system "
        "classified automatically (match / non-match). Pairs routed to "
        "manual review are counted separately and excluded from those "
        "metrics, so a high F1 can coexist with a high manual-review rate.",
        "",
    ]
    titles = {
        "benchmark": "Benchmark dataset (150 synthetic pairs)",
        "supplementary": "Supplementary dataset (name order, punctuation, "
                         "multi-part, mixed script)",
    }
    for key, report in reports.items():
        overall = report["overall"]
        lines += [
            f"## {titles.get(key, key)}",
            "",
            f"- Pairs: {overall['total']}",
            f"- Automatic coverage: {overall['automatic_coverage']:.1%}",
            f"- Manual-review rate: {overall['manual_review_rate']:.1%}",
            f"- Errors: {overall['error_count']}",
            f"- Verdict counts: {report['verdict_counts']}",
            "",
            *_metrics_table(report["by_category"], overall),
            "",
        ]
        if report["misclassified_cases"]:
            lines += ["### Misclassified pairs", ""]
            for c in report["misclassified_cases"]:
                lines.append(
                    f"- `{c['name1']}` vs `{c['name2']}` "
                    f"(label {c['label']}, predicted {c['predicted_label']}, "
                    f"score {c['similarity_score']})"
                )
            lines.append("")
        if report["manual_review_cases"]:
            lines += ["### Pairs routed to manual review", ""]
            for c in report["manual_review_cases"]:
                lines.append(
                    f"- `{c['name1']}` vs `{c['name2']}` "
                    f"(category {c['category']}, score "
                    f"{c['similarity_score']})"
                )
            lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    text = render_markdown_report()
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as handle:
            handle.write(text)
    else:
        print(text)
