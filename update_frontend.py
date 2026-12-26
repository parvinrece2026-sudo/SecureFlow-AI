from pathlib import Path

path = Path("frontend/src/App.jsx")
source = path.read_text(encoding="utf-8")

replacements = [
    (
        "import { useState } from 'react'",
        "import { useEffect, useState } from 'react'"
    ),
    (
        "  const [scanned, setScanned] = useState(false)",
        """  const [scanned, setScanned] = useState(false)
  const [serverStats, setServerStats] = useState(null)
  const [scanHistory, setScanHistory] = useState([])

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        const response = await fetch(`${API_URL}/api/dashboard`)
        if (!response.ok) return
        const data = await response.json()
        setServerStats(data)
      } catch {
        console.warn('Dashboard statistics are temporarily unavailable.')
      }
    }

    loadDashboard()
  }, [])"""
    ),
    (
        "      setScanned(true)",
        """      setScanned(true)

      setScanHistory(current => [
        {
          id: Date.now(),
          time: new Date().toLocaleTimeString(),
          language,
          total: data.summary?.total ?? 0,
          critical: data.summary?.critical ?? 0,
          high: data.summary?.high ?? 0,
          medium: data.summary?.medium ?? 0
        },
        ...current
      ].slice(0, 8))

      try {
        const statsResponse = await fetch(`${API_URL}/api/dashboard`)
        if (statsResponse.ok) {
          setServerStats(await statsResponse.json())
        }
      } catch {
        console.warn('Could not refresh dashboard statistics.')
      }"""
    ),
    (
        "<div className=\"stat-number\">{summary ? summary.total : '—'}</div>",
        "<div className=\"stat-number\">{serverStats ? serverStats.total_findings : '—'}</div>"
    ),
    (
        "<div className=\"stat-foot\">Issues detected in latest scan</div>",
        "<div className=\"stat-foot\">Findings across all scans since server start</div>"
    ),
    (
        "<div className=\"stat-number\">{summary ? summary.critical : '—'}</div>",
        "<div className=\"stat-number\">{serverStats ? serverStats.critical : '—'}</div>"
    ),
    (
        "<div className=\"stat-number\">{summary ? summary.high : '—'}</div>",
        "<div className=\"stat-number\">{serverStats ? serverStats.high : '—'}</div>"
    ),
    (
        "<div className=\"stat-number\">{summary ? summary.medium : '—'}</div>",
        "<div className=\"stat-number\">{serverStats ? serverStats.medium : '—'}</div>"
    ),
    (
        "        <footer className=\"footer\">",
        """        <section className="history-section panel" id="history">
          <div className="section-heading">
            <div>
              <div className="eyebrow">RECENT ACTIVITY</div>
              <h2>Scan History</h2>
              <p>Your eight most recent scans in this browser session.</p>
            </div>
            <span className="result-count">{scanHistory.length} SCANS</span>
          </div>

          {scanHistory.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">◷</div>
              <h3>No scan history yet</h3>
              <p>Completed scans will appear here during this browser session.</p>
            </div>
          ) : (
            <div className="history-list">
              {scanHistory.map(item => (
                <div className="history-row" key={item.id}>
                  <div className="history-main">
                    <strong>{item.language.toUpperCase()} scan</strong>
                    <span>{item.time}</span>
                  </div>
                  <div className="history-results">
                    <span>{item.total} findings</span>
                    <span className="history-critical">{item.critical} critical</span>
                    <span>{item.high} high</span>
                    <span>{item.medium} medium</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <footer className="footer">"""
    )
]

for old, new in replacements:
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"Update stopped: expected one match, found {count} for: {old[:75]}"
        )
    source = source.replace(old, new, 1)

path.write_text(source, encoding="utf-8")
print("Dashboard statistics and scan history updated successfully.")
