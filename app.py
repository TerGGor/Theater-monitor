# app.py
import csv
import os

from flask import Flask, render_template_string, redirect, url_for

from site_checker import load_theater_urls, check_sites_and_log

app = Flask(__name__)


def load_statuses(log_path: str = "changes_log.csv"):
    """
    Read the CSV log and return last known status for each URL.
    """
    if not os.path.exists(log_path) or os.path.getsize(log_path) == 0:
        return []

    last_rows = {}  # url -> row dict

    with open(log_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            url = row.get("url", "")
            if not url:
                continue
            # last row in file = latest status
            last_rows[url] = row

    result = []
    for url, row in last_rows.items():
        result.append(
            {
                "url": url,
                "timestamp": row.get("timestamp", ""),
                "status": row.get("status", ""),
                "hash": row.get("hash", ""),
            }
        )

    # sort by url for stable display
    result.sort(key=lambda x: x["url"])
    return result


TEMPLATE = """
<!doctype html>
<html>
<head>
    <meta charset="utf-8">
    <title>Theater Monitor Dashboard</title>
    <style>
        body { font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif; margin: 20px; }
        h1 { margin-bottom: 10px; }
        table { border-collapse: collapse; width: 100%; max-width: 900px; margin-top: 15px; }
        th, td { border: 1px solid #ccc; padding: 8px 10px; font-size: 14px; }
        th { background: #f3f3f3; text-align: left; }
        .status-changed { color: #b30000; font-weight: 600; }
        .status-no_change { color: #008000; }
        .status-first_check { color: #0066cc; }
        .status-error { color: #ff6600; font-weight: 600; }
        .hash { font-family: monospace; font-size: 11px; max-width: 320px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .top-bar { display: flex; align-items: center; gap: 16px; margin-bottom: 10px; }
        .btn {
            padding: 6px 14px;
            border-radius: 4px;
            border: 1px solid #555;
            background: #f5f5f5;
            cursor: pointer;
            font-size: 13px;
        }
        .btn:hover {
            background: #e2e2e2;
        }
    </style>
</head>
<body>
    <div class="top-bar">
        <h1>Theater Monitor Dashboard</h1>
        <form action="{{ url_for('run_check') }}" method="get">
            <button type="submit" class="btn">Run check now</button>
        </form>
    </div>

    <p>Total sites: {{ statuses|length }}</p>

    {% if statuses %}
    <table>
        <thead>
            <tr>
                <th>URL</th>
                <th>Last checked</th>
                <th>Status</th>
                <th>Hash (short)</th>
            </tr>
        </thead>
        <tbody>
        {% for row in statuses %}
            <tr>
                <td><a href="{{ row.url }}" target="_blank">{{ row.url }}</a></td>
                <td>{{ row.timestamp }}</td>
                <td class="status-{{ row.status }}">
                    {{ row.status }}
                </td>
                <td class="hash">
                    {{ row.hash[:16] }}...
                </td>
            </tr>
        {% endfor %}
        </tbody>
    </table>
    {% else %}
        <p>No data yet. Run <code>python main.py</code> at least once to generate logs.</p>
    {% endif %}
</body>
</html>
"""


@app.route("/")
def dashboard():
    statuses = load_statuses()
    return render_template_string(TEMPLATE, statuses=statuses)


@app.route("/run-check")
def run_check():
    """
    Manually trigger site check from the dashboard.
    """
    urls = load_theater_urls("theaters.json")
    changed_sites, total_checked = check_sites_and_log(
        urls,
        state_path="site_state.json",
        log_path="changes_log.csv",
    )
    # We ignore changed_sites here, dashboard will show latest statuses
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)