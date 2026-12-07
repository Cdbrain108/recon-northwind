import type { ComponentType } from "react"
import type { StepStatus, Trace } from "./data"

const stepLabels: Record<StepStatus, string> = {
  ok: "Passed",
  flagged: "Flagged",
  skipped: "Skipped",
  blocked: "Blocked",
}

type AuditEvent = {
  id: string
  actor: { id: string; name: string; kind: "system" }
  action: string
  target: string
  category: string
  occurredAt: string
  timeLabel: string
  day: { id: string; label: string }
  description: string
}

// The licensed file is installed by the official beUI Pro registry. No premium source is bundled.
const path = "./components/premium/audit-trail/audit-trail.tsx"
const licensed = import.meta.glob<{ AuditTrail: ComponentType<{ events: AuditEvent[]; title: string }> }>(
  "./components/premium/audit-trail/audit-trail.tsx", { eager: true },
)
const AuditTrail = licensed[path]?.AuditTrail

export function RunSteps({ trace }: { trace: Trace }) {
  if (AuditTrail) {
    const date = new Date(trace.created_at)
    const dayId = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`
    const events = trace.steps.map((step, index) => ({
      id: `${trace.id}-${index}`,
      actor: { id: "recon", name: "Recon", kind: "system" as const },
      action: "recorded",
      target: step.title,
      category: step.title,
      occurredAt: trace.created_at,
      timeLabel: date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      day: { id: dayId, label: date.toLocaleDateString() },
      description: step.detail,
    })).reverse()
    return <AuditTrail events={events} title="Run steps" />
  }

  return (
    <section className="panel section-panel" aria-labelledby="step-title">
      <div className="step-head">
        <div>
          <h3 id="step-title">Run steps (Execution pipeline)</h3>
          <p className="step-subtitle">Shows where Recon passed, skipped, or flagged the request.</p>
        </div>
      </div>
      <p className="component-note">
        Stand-in component (not beUI Pro) · Install <code>@beui-pro/audit-trail</code> with <code>BEUI_PRO_TOKEN</code> to swap in <code>AuditTrail</code>.
      </p>
      <ol className="timeline">
        {trace.steps.map((step, index) => {
          const status: StepStatus = step.status ?? "ok"
          return (
            <li key={`${index}-${step.title}`} className={`step-${status}`}>
              <span aria-hidden="true" />
              <div>
                <div className="step-row">
                  <strong>{step.title}</strong>
                  <span className={`step-pill ${status}`}>{stepLabels[status]}</span>
                </div>
                <p>{step.detail}</p>
              </div>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
