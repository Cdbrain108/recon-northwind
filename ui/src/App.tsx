import { useQuery } from "@tanstack/react-query"
import { readApi, useTraceSelection, type Action, type FindingStatus, type Trace, type TraceSummary } from "./data"
import { RunSteps } from "./RunSteps"

const actions: Record<Action, string> = { ask: "Confirm first", block: "Blocked", warn: "Warning", pass: "Passed" }
const statuses: Record<FindingStatus, string> = {
  conflict: "Conflict",
  missing: "Missing context",
  satisfied: "Condition reported",
  out_of_scope: "Outside scope",
  tradeoff: "Trade-off",
  ambiguous: "Needs clarification",
}
const dates = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" })

function ActionBadge({ action }: { action: Action }) {
  return <span className={`badge ${action}`}><i aria-hidden="true" />{actions[action]}</span>
}

function TraceDetails({ trace }: { trace: Trace }) {
  return (
    <article className="detail" aria-label="Selected check">
      <section className={`panel verdict ${trace.action}`}>
        <div className="verdict-meta">
          <ActionBadge action={trace.action} />
          <time dateTime={trace.created_at}>{dates.format(new Date(trace.created_at))}</time>
        </div>
        <h2>{trace.summary}</h2>
        <p className="verdict-why">{trace.next_step}</p>
        {trace.request && (
          <blockquote className="checked-request">
            <span>1. Question / Plan checked</span>
            <p>{trace.request}</p>
          </blockquote>
        )}
        <span className="trace-id" title={trace.id}>Trace {trace.id.slice(0, 8)}</span>
      </section>

      {trace.questions.length > 0 && (
        <section className="panel section-panel questions" aria-labelledby="question-title">
          <h3 id="question-title">2. Questions to answer first</h3>
          <ul>{trace.questions.map((question) => <li key={question}>{question}</li>)}</ul>
        </section>
      )}

      {trace.sources.length > 0 && (
        <section className="panel section-panel" aria-labelledby="policies-title">
          <h3 id="policies-title">3. Northwind policies checked</h3>
          <div className="sources">
            {[...trace.sources]
              .sort((a, b) => {
                const fa = trace.findings.find((item) => item.policy_id === a.id)?.status === "out_of_scope" ? 1 : 0
                const fb = trace.findings.find((item) => item.policy_id === b.id)?.status === "out_of_scope" ? 1 : 0
                return fa - fb
              })
              .map((source) => {
                const finding = trace.findings.find((item) => item.policy_id === source.id)
                const isOutOfScope = finding?.status === "out_of_scope"
                return (
                  <details key={source.id} open={!isOutOfScope}>
                    <summary>
                      <span className="source-name"><code>{source.id}</code><strong>{source.title}</strong></span>
                      {finding && (
                        <span className="finding-meta">
                          <span className={`method-pill ${finding.method}`}>{finding.method === "judge" ? "AI judge" : "Rule check"}</span>
                          <span className={`finding-label ${finding.status}`}>{isOutOfScope ? "Not triggered" : statuses[finding.status]}</span>
                        </span>
                      )}
                    </summary>
                    <div className="source-body">
                      {finding && <p className="finding">{finding.detail}</p>}
                      <dl>
                        <dt>Policy</dt><dd>{source.rule}</dd>
                        <dt>Why it exists</dt><dd>{source.why}</dd>
                      </dl>
                      <code className="source-path">{source.path} · {source.version}</code>
                    </div>
                  </details>
                )
              })}
          </div>
        </section>
      )}

      <RunSteps trace={trace} />
    </article>
  )
}

export function App() {
  const { selectedId, select } = useTraceSelection()
  const recent = useQuery({
    queryKey: ["traces"],
    queryFn: ({ signal }) => readApi<TraceSummary[]>("traces", signal),
    refetchInterval: 5000,
  })
  const id = recent.data?.find((item) => item.id === selectedId)?.id ?? recent.data?.[0]?.id
  const detail = useQuery({
    queryKey: ["trace", id],
    queryFn: ({ signal }) => readApi<Trace>(`traces/${id}`, signal),
    enabled: Boolean(id),
    staleTime: Infinity,
  })

  function refresh() {
    void recent.refetch()
    if (id && detail.isError) void detail.refetch()
  }

  return (
    <>
      <header className="masthead">
        <div className="shell brand"><div className="mark" aria-hidden="true">R</div><strong>Recon</strong><span>Northwind</span></div>
      </header>
      <main className="shell">
        <div className="intro">
          <div><h1>Decision traces</h1><p>Review the policy checks Recon ran for your AI tools.</p></div>
          <button className="refresh" onClick={refresh} disabled={recent.isFetching}>Refresh</button>
        </div>
        {recent.isError && <p className="message" role="alert">Could not load checks. Confirm the trace API is running, then refresh.</p>}
        <div className="layout">
          <section className="panel recent" aria-labelledby="recent-title">
            <div className="recent-head"><h2 id="recent-title">Recent checks</h2>{recent.data && <span>{recent.data.length}</span>}</div>
            {recent.isPending && <p className="list-note" role="status">Loading checks…</p>}
            {recent.data?.length === 0 && <p className="list-note">Run a check from your AI client or start the demo.</p>}
            {recent.data && recent.data.length > 0 && (
              <ul>
                {recent.data.map((item) => (
                  <li key={item.id}>
                    <button type="button" className="run" aria-pressed={item.id === id} onClick={() => select(item.id)}>
                      <ActionBadge action={item.action} />
                      <strong>{item.summary}</strong>
                      {item.request && <span className="run-request">{item.request}</span>}
                      <time dateTime={item.created_at}>{dates.format(new Date(item.created_at))}</time>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
          {detail.data && <TraceDetails key={detail.data.id} trace={detail.data} />}
          {id && detail.isPending && <div className="panel placeholder" role="status">Loading selected check…</div>}
          {id && detail.isError && <div className="panel placeholder" role="alert">Could not load this check. Try refreshing.</div>}
          {!id && recent.data?.length === 0 && <div className="panel placeholder">Check results and policy citations will appear here.</div>}
        </div>
      </main>
    </>
  )
}
