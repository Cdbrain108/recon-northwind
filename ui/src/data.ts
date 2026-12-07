import { create } from "zustand"

export type Action = "block" | "ask" | "warn" | "pass"
export type FindingStatus = "conflict" | "missing" | "satisfied" | "out_of_scope" | "tradeoff" | "ambiguous"

export type TraceSummary = { id: string; created_at: string; action: Action; summary: string; request?: string }
export type StepStatus = "ok" | "flagged" | "skipped" | "blocked"
export type Step = { title: string; detail: string; status?: StepStatus }
export type Trace = TraceSummary & {
  next_step: string
  questions: string[]
  sources: { id: string; title: string; path: string; version: string; rule: string; why: string }[]
  findings: { policy_id: string; status: FindingStatus; detail: string; method: "rule" | "judge" }[]
  steps: Step[]
}

export const useTraceSelection = create<{ selectedId: string | null; select: (id: string) => void }>((set) => ({
  selectedId: null,
  select: (selectedId) => set({ selectedId }),
}))

export async function readApi<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(`/api/${path}`, { signal })
  if (!response.ok) throw new Error(`Trace API returned HTTP ${response.status}.`)
  return response.json() as Promise<T>
}
