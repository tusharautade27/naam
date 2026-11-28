import type {
  AnalysisResponse,
  BulkRowResult,
  BulkScreenResponse,
  ComprehensiveEvaluationResponse,
  EvaluationResponse,
  InvestigateResponse,
  SingleAdversaryResponse,
  WatchlistResponse,
} from './types'

export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, init)
  } catch {
    throw new Error(
      `Unable to reach the NAAM API at ${API_BASE_URL}. ` +
        'Check that the backend is running.',
    )
  }

  let data: unknown = null
  try {
    data = await response.json()
  } catch {
    // Non-JSON body; handled below.
  }

  if (!response.ok) {
    const detail =
      data && typeof data === 'object' && 'detail' in data
        ? String((data as { detail: unknown }).detail)
        : ''
    throw new Error(detail || `Request failed (HTTP ${response.status}).`)
  }

  return data as T
}

export function analyzeNames(
  originalName: string,
  candidateName: string,
): Promise<AnalysisResponse> {
  return request<AnalysisResponse>('/api/v1/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      original_name: originalName,
      candidate_name: candidateName,
    }),
  })
}

export function investigateNames(payload: {
  original_name: string
  candidate_name: string
  original_dob?: string
  candidate_dob?: string
  original_location?: string
  candidate_location?: string
  original_aliases?: string[]
  candidate_aliases?: string[]
}): Promise<InvestigateResponse> {
  return request<InvestigateResponse>('/api/v1/investigate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function screenWatchlist(payload: {
  query_name: string
  dob?: string
  location?: string
  top_k?: number
}): Promise<WatchlistResponse> {
  return request<WatchlistResponse>('/api/v1/screen/watchlist', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export async function bulkScreenCsv(file: File): Promise<BulkScreenResponse> {
  const formData = new FormData()
  formData.append('file', file)
  return request<BulkScreenResponse>('/api/v1/screen/bulk', {
    method: 'POST',
    body: formData,
  })
}

export async function exportBulkResultsCsv(rows: BulkRowResult[]): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/api/v1/screen/bulk/export`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ rows }),
  })
  if (!response.ok) {
    throw new Error(`CSV export failed (HTTP ${response.status}).`)
  }
  return response.blob()
}

export function updateReviewStatus(payload: {
  case_key: string
  status: string
  reviewer_note?: string
}): Promise<{ case_key: string; status: string; updated_at_utc: string }> {
  return request('/api/v1/review/status', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function runAdversaryOnName(name: string): Promise<SingleAdversaryResponse> {
  return request<SingleAdversaryResponse>('/api/v1/adversary/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  })
}

export function fetchEvaluation(): Promise<EvaluationResponse> {
  return request<EvaluationResponse>('/api/v1/evaluation')
}

export function fetchComprehensiveEvaluation(
  alpha = 0.15,
): Promise<ComprehensiveEvaluationResponse> {
  return request<ComprehensiveEvaluationResponse>(
    `/api/v1/evaluation/comprehensive?alpha=${encodeURIComponent(alpha)}`,
  )
}
