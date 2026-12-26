import { useEffect, useState } from 'react'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const IS_PRODUCTION = import.meta.env.PROD

const initialCode = `password = 'demo12345'
user_input = input("Enter expression: ")
eval(user_input)

print("Application started")`

function App() {
  const [code, setCode] = useState(initialCode)
  const [language, setLanguage] = useState('python')
  const [findings, setFindings] = useState([])
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [scanned, setScanned] = useState(false)
  const [serverStats, setServerStats] = useState(null)
  const [scanHistory, setScanHistory] = useState([])

  const [mrProject, setMrProject] = useState('gitlab-org/gitlab')
  const [mrIid, setMrIid] = useState('286707')
  const [mrReport, setMrReport] = useState(null)
  const [mrLoading, setMrLoading] = useState(false)
  const [mrError, setMrError] = useState('')

  const reviewMergeRequest = async () => {
    if (!mrProject.trim() || !mrIid.trim() || !/^\d+$/.test(mrIid.trim())) {
      setMrError('Enter a valid GitLab project path and numeric Merge Request IID.')
      return
    }

    setMrLoading(true)
    setMrError('')
    setMrReport(null)

    try {
      const response = await fetch(`/api/gitlab/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project: mrProject.trim(),
          mr_iid: Number(mrIid)
        })
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Merge Request review failed.')
      }

      setMrReport(data.report)
    } catch (err) {
      setMrError(
        err.message.includes('Failed to fetch')
          ? 'Cannot connect to the backend. Make sure FastAPI is running on port 8000.'
          : err.message
      )
    } finally {
      setMrLoading(false)
    }
  }

  const [selectedScan, setSelectedScan] = useState(null)
  const [detailsLoading, setDetailsLoading] = useState(false)
  const [detailsError, setDetailsError] = useState('')

  const refreshDashboard = async () => {
    try {
      const response = await fetch(`${API_URL}/api/dashboard`)
      if (response.ok) {
        setServerStats(await response.json())
      }
    } catch {
      console.warn('Dashboard statistics are temporarily unavailable.')
    }
  }

  const refreshHistory = async () => {
    try {
      const response = await fetch(`${API_URL}/api/history`)
      if (response.ok) {
        const data = await response.json()
        setScanHistory(data.scans || [])
      }
    } catch {
      console.warn('Scan history is temporarily unavailable.')
    }
  }

  useEffect(() => {
    refreshDashboard()
    refreshHistory()
  }, [])

  const scanCode = async () => {
    if (!code.trim()) {
      setError('Please enter code before starting the scan.')
      return
    }

    setLoading(true)
    setError('')
    setScanned(false)

    try {
      const response = await fetch(`${API_URL}/api/scan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, language })
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail?.[0]?.msg || 'The scan request failed.')
      }

      setFindings(data.findings || [])
      setSummary(data.summary || null)
      setScanned(true)

      await Promise.all([
        refreshDashboard(),
        refreshHistory()
      ])

    } catch (err) {
      setError(
        err.message.includes('Failed to fetch')
          ? 'Cannot connect to the backend. Make sure FastAPI is running on port 8000.'
          : err.message
      )
    } finally {
      setLoading(false)
    }
  }

  const severityClass = (severity) =>
    severity?.toLowerCase() || 'low'

  const viewScanDetails = async (scanId) => {
    setDetailsLoading(true)
    setDetailsError('')
    setSelectedScan(null)

    try {
      const response = await fetch(`${API_URL}/api/history/${scanId}`)
      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to load scan details.')
      }

      setSelectedScan(data)
    } catch (err) {
      setDetailsError(err.message)
    } finally {
      setDetailsLoading(false)
    }
  }

  const closeScanDetails = () => {
    setSelectedScan(null)
    setDetailsError('')
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">S</div>
          <div>
            <h2>SECUREFLOW<span>AI</span></h2>
            <p>CODE SECURITY PLATFORM</p>
          </div>
        </div>

        <div className="side-label">WORKSPACE</div>
        <nav className="navigation">
          <a className="nav-item active" href="#dashboard"><span>?</span> Dashboard</a>
          <a className="nav-item" href="#scanner"><span>?</span> Code Scanner</a>
          <a className="nav-item" href="#results"><span>?</span> Findings</a>
          {!IS_PRODUCTION && <a className="nav-item" href="#gitlab-review"><span>?</span> GitLab MR Review</a>}
        </nav>

        <div className="sidebar-bottom">
          <div className="system-card">
            <div className="system-heading"><span className="online-dot"></span> System status</div>
            <strong>API Connected</strong>
            <small>Local analysis engine</small>
          </div>
          <div className="version">SECUREFLOW AI <span>v1.0.0</span></div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> Security Overview</div>
          <div className="topbar-right">
            <span className="status-pill"><span className="online-dot"></span> Scanner ready</span>
            <div className="avatar">SF</div>
          </div>
        </header>

        <section className="page-heading" id="dashboard">
          <div>
            <div className="eyebrow">APPLICATION SECURITY / OVERVIEW</div>
            <h1>Security Dashboard</h1>
            <p>Analyze source code, identify potential risks, and review security findings.</p>
          </div>
          <button
            className="primary-button heading-button"
            onClick={() => document.getElementById('scanner')?.scrollIntoView({ behavior: 'smooth' })}
          >
            <span>+</span> New scan
          </button>
        </section>

        <section className="stats-grid">
          <div className="stat-card">
            <div className="stat-top"><span>Total findings</span><span className="stat-icon purple">?</span></div>
            <div className="stat-number">{serverStats ? serverStats.total_findings : '—'}</div>
            <div className="stat-foot">Findings across saved scans</div>
          </div>

          <div className="stat-card">
            <div className="stat-top"><span>Critical</span><span className="stat-icon red">!</span></div>
            <div className="stat-number">{serverStats ? serverStats.critical : '—'}</div>
            <div className="stat-foot">Latest scan: critical findings</div>
          </div>

          <div className="stat-card">
            <div className="stat-top"><span>High severity</span><span className="stat-icon orange">?</span></div>
            <div className="stat-number">{serverStats ? serverStats.high : '—'}</div>
            <div className="stat-foot">Latest scan: high findings</div>
          </div>

          <div className="stat-card">
            <div className="stat-top"><span>Medium severity</span><span className="stat-icon yellow">?</span></div>
            <div className="stat-number">{serverStats ? serverStats.medium : '—'}</div>
            <div className="stat-foot">Latest scan: medium findings</div>
          </div>
        </section>

        <section className="scanner-section panel" id="scanner">
          <div className="section-heading">
            <div>
              <div className="eyebrow">ANALYSIS ENGINE</div>
              <h2>Code Security Scanner</h2>
              <p>Submit source code to identify potential security concerns.</p>
            </div>
            <span className="engine-tag"><span className="online-dot"></span> Engine online</span>
          </div>

          <div className="editor-toolbar">
            <div className="file-label"><span className="file-symbol">?</span> source-code <span className="file-muted">/ editor</span></div>
            <select value={language} onChange={(e) => setLanguage(e.target.value)} aria-label="Programming language">
              <option value="python">Python</option>
              <option value="javascript">JavaScript</option>
              <option value="java">Java</option>
              <option value="php">PHP</option>
            </select>
          </div>

          <div className="editor">
            <div className="line-numbers">
              {code.split('\n').map((_, index) => <span key={index}>{index + 1}</span>)}
            </div>
            <textarea
              spellCheck="false"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              aria-label="Source code editor"
              placeholder="Paste your source code here..."
            />
          </div>

          <div className="editor-footer">
            <span>{code.split('\n').length} lines <span className="footer-separator">•</span> {language.toUpperCase()}</span>
            <span>Rule-based security analysis</span>
          </div>

          {error && <div className="error-message">? {error}</div>}

          <div className="scan-actions">
            <p>Review your code before starting the analysis.</p>
            <button className="primary-button scan-button" onClick={scanCode} disabled={loading}>
              {loading ? <><span className="spinner"></span> Analyzing...</> : <><span>?</span> Run security scan</>}
            </button>
          </div>
        </section>

        {!IS_PRODUCTION && (
          <section className="panel" id="gitlab-review">
            <div className="section-heading">
              <div>
                <div className="eyebrow">GITLAB INTEGRATION</div>
                <h2>Merge Request Review</h2>
                <p>Retrieve a GitLab Merge Request and run the SecureFlow review pipeline.</p>
              </div>
              <span className="engine-tag">API connected</span>
            </div>

            <div className="editor-toolbar">
              <label htmlFor="mr-project">GitLab project path</label>
              <input id="mr-project" value={mrProject}
                onChange={(e) => setMrProject(e.target.value)}
                placeholder="group/project" />
            </div>

            <div className="editor-toolbar">
              <label htmlFor="mr-iid">Merge Request IID</label>
              <input id="mr-iid" type="number" min="1" value={mrIid}
                onChange={(e) => setMrIid(e.target.value)}
                placeholder="286707" />
            </div>

            {mrError && <div className="error-message">? {mrError}</div>}

            <div className="scan-actions">
              <p>Configured rule-based prototype analysis.</p>
              <button type="button" className="primary-button scan-button"
                onClick={reviewMergeRequest} disabled={mrLoading}>
                {mrLoading ? 'Reviewing...' : 'Analyze Merge Request'}
              </button>
            </div>

            {mrReport && (
              <div className="findings-list">
                <article className="finding-card">
                  <div className="finding-content">
                    <div className="eyebrow">CONSOLIDATED REVIEW</div>
                    <h3>{mrReport.merge_request.title}</h3>
                    <p>MR !{mrReport.merge_request.iid} ? {mrReport.merge_request.state} ? {mrReport.merge_request.author}</p>
                    <p>
                      <a href={mrReport.merge_request.web_url} target="_blank" rel="noreferrer">
                        Open Merge Request on GitLab ?
                      </a>
                    </p>
                    <div className="history-results">
                      <span>{mrReport.change_summary.changed_files.length} changed files</span>
                      <span>{mrReport.change_summary.added_lines} additions</span>
                      <span>{mrReport.change_summary.removed_lines} deletions</span>
                      <span>{mrReport.findings_summary.total_findings} findings</span>
                    </div>
                    <div className="recommendation">
                      <strong>Review priority:</strong> {mrReport.review_priority}
                    </div>
                    <p>{mrReport.final_recommendation}</p>
                  </div>
                </article>

                <article className="finding-card">
                  <div className="finding-content">
                    <h3>Analysis modules</h3>
                    {Object.entries(mrReport.agent_status).map(([name, status]) => (
                      <div className="history-row" key={name}>
                        <span>{name.replaceAll('_', ' ')}</span>
                        <span className="status-pill">{status}</span>
                      </div>
                    ))}
                  </div>
                </article>

                <article className="finding-card">
                  <div className="finding-content">
                    <div className="eyebrow">ADAPTIVE MACHINE LEARNING</div>
                    <h3>Adaptive AI Risk Assessment</h3>
                    {(() => {
                      const ml = mrReport.adaptive_ml_assessment
                      const count = ml?.training_examples ?? 0
                      const ready = ml?.model_status === 'trained_prototype'

                      return (
                        <>
                          <div className="history-row">
                            <span>Model</span>
                            <span className="status-pill">River Adaptive Random Forest</span>
                          </div>
                          <div className="history-row">
                            <span>Training examples</span>
                            <strong>{count} / 30</strong>
                          </div>
                          <div className="history-row">
                            <span>Model status</span>
                            <span className="status-pill">
                              {ready ? 'Trained prototype' : 'Training required'}
                            </span>
                          </div>
                          {ready ? (
                            <>
                              <div className="history-row">
                                <span>Predicted priority</span>
                                <strong>{ml.prediction}</strong>
                              </div>
                              <div className="history-row">
                                <span>Model confidence</span>
                                <strong>
                                  {ml.confidence == null
                                    ? 'Not available'
                                    : `${(ml.confidence * 100).toFixed(1)}%`}
                                </strong>
                              </div>
                            </>
                          ) : (
                            <p>
                              {ml?.message ||
                                'Human-reviewed examples are required before an ML prediction can be displayed.'}
                            </p>
                          )}
                          <p>
                            This model learns from human-reviewed merge requests.
                            Its output is decision support, not a replacement for
                            maintainer review.
                          </p>
                        </>
                      )
                    })()}
                  </div>
                </article>

                <article className="finding-card">
                  <div className="finding-content">
                    <h3>Configured check findings</h3>
                    {mrReport.findings_summary.findings.length === 0 ? (
                      <p>No matches from configured checks. This does not guarantee security.</p>
                    ) : (
                      mrReport.findings_summary.findings.map((finding, index) => (
                        <div key={index}>
                          <strong>{finding.title || finding.rule_id || 'Finding'}</strong>
                          <p>{finding.description || finding.message || 'Review this finding.'}</p>
                        </div>
                      ))
                    )}
                  </div>
                </article>

                <div className="disclaimer">
                  Rule-based prototype analysis only. Priority is not a validated risk score.
                  A human maintainer must make the final decision.
                </div>
              </div>
            )}
          </section>
        )}

        <section className="results-section panel" id="results">
          <div className="section-heading results-heading">
            <div>
              <div className="eyebrow">SCAN OUTPUT</div>
              <h2>Security Findings</h2>
              <p>{scanned ? `${findings.length} finding(s) returned by the scanner.` : 'Run a scan to view detected security issues.'}</p>
            </div>
            {scanned && <span className="result-count">{findings.length} RESULTS</span>}
          </div>

          {!scanned ? (
            <div className="empty-state">
              <div className="empty-icon">?</div>
              <h3>Waiting for your first scan</h3>
              <p>Your security analysis results will appear here.</p>
            </div>
          ) : findings.length === 0 ? (
            <div className="empty-state success-state">
              <div className="empty-icon">?</div>
              <h3>No findings detected</h3>
              <p>The current scanner rules did not identify any matching issues. This does not guarantee that the code is secure.</p>
            </div>
          ) : (
            <div className="findings-list">
              {findings.map((finding, index) => (
                <article className="finding-card" key={`${finding.id}-${index}`}>
                  <div className={`severity-indicator ${severityClass(finding.severity)}`}></div>
                  <div className="finding-content">
                    <div className="finding-title-row">
                      <h3>{finding.title}</h3>
                      <span className={`severity-badge ${severityClass(finding.severity)}`}>{finding.severity}</span>
                    </div>
                    <p>{finding.description}</p>
                    <div className="recommendation"><strong>Recommendation:</strong> {finding.recommendation}</div>
                    <div className="finding-meta"><span>{finding.id}</span><span>Line {finding.line}</span></div>
                  </div>
                </article>
              ))}
            </div>
          )}

          <div className="disclaimer">SECUREFLOW AI provides preliminary rule-based analysis. Findings should be verified by a developer or security reviewer.</div>
        </section>

        <section className="history-section panel" id="history">
          <div className="section-heading">
            <div>
              <div className="eyebrow">RECENT ACTIVITY</div>
              <h2>Scan History</h2>
              <p>Your eight most recent saved scans.</p>
            </div>
            <span className="result-count">{scanHistory.length} SCANS</span>
          </div>

          {scanHistory.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">?</div>
              <h3>No scan history yet</h3>
              <p>Completed scans will appear here after the first scan.</p>
            </div>
          ) : (
            <div className="history-list">
              {scanHistory.map(item => (
                <div className="history-row" key={item.id}>
                  <div className="history-main">
                    <strong>{item.language.toUpperCase()} scan</strong>
                    <span>{item.scanned_at || 'Saved scan'}</span>
                  </div>

                  <div className="history-results">
                    <span>{item.total_findings} findings</span>
                    <span className="history-critical">{item.critical} critical</span>
                    <span>{item.high} high</span>
                    <span>{item.medium} medium</span>
                  </div>

                  <button
                    type="button"
                    className="view-details-btn"
                    onClick={() => viewScanDetails(item.id)}
                  >
                    View Details ?
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>

        {detailsLoading && (
          <section className="panel scan-details-panel">
            <p>Loading saved scan details...</p>
          </section>
        )}

        {detailsError && (
          <section className="panel scan-details-panel">
            <p className="error-message">? {detailsError}</p>
            <button className="view-details-btn" onClick={closeScanDetails}>
              Close
            </button>
          </section>
        )}

        {selectedScan && (
          <section className="panel scan-details-panel" id="scan-details">
            <div className="section-heading">
              <div>
                <div className="eyebrow">SAVED SCAN REPORT</div>
                <h2>Scan #{selectedScan.scan.id} Details</h2>
                <p>
                  {selectedScan.scan.language.toUpperCase()} · {selectedScan.scan.scanned_at}
                </p>
              </div>

              <button
                type="button"
                className="view-details-btn"
                onClick={closeScanDetails}
              >
                Close ×
              </button>
            </div>

            <div className="history-results">
              <span>{selectedScan.scan.total_findings} findings</span>
              <span className="history-critical">{selectedScan.scan.critical} critical</span>
              <span>{selectedScan.scan.high} high</span>
              <span>{selectedScan.scan.medium} medium</span>
              <span>{selectedScan.scan.low} low</span>
            </div>

            {selectedScan.findings.length === 0 ? (
              <div className="empty-state success-state">
                <h3>No findings in this scan</h3>
                <p>The scanner did not return any matching rule findings.</p>
              </div>
            ) : (
              <div className="findings-list">
                {selectedScan.findings.map((finding, index) => (
                  <article className="finding-card" key={`${finding.id}-${index}`}>
                    <div className={`severity-indicator ${severityClass(finding.severity)}`}></div>

                    <div className="finding-content">
                      <div className="finding-title-row">
                        <h3>{finding.title}</h3>
                        <span className={`severity-badge ${severityClass(finding.severity)}`}>
                          {finding.severity}
                        </span>
                      </div>

                      <p>{finding.description}</p>

                      <div className="recommendation">
                        <strong>Recommendation:</strong> {finding.recommendation}
                      </div>

                      <div className="finding-meta">
                        <span>{finding.id}</span>
                        <span>Line {finding.line}</span>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            )}

            <div className="disclaimer">
              These are saved results from the original scan. They are preliminary rule-based findings, not a guarantee that the code is secure.
            </div>
          </section>
        )}

        <footer className="footer">
          <span>© 2026 SECUREFLOW AI</span>
          <span>Built for safer code reviews.</span>
        </footer>
      </main>
    </div>
  )
}

export default App