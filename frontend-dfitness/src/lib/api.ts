import { firebaseAuth } from '@/lib/firebase'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1').replace(/\/$/, '')

type ApiErrorBody = {
  detail?: string | Array<{ msg?: string; loc?: Array<string | number> }>
  message?: string
}

async function buildHeaders(init: RequestInit, accept: string): Promise<Headers> {
  const headers = new Headers(init.headers)
  headers.set('Accept', accept)
  const isFormData = typeof FormData !== 'undefined' && init.body instanceof FormData
  if (init.body && !isFormData && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  // Firebase refreshes an expired ID token automatically. The backend derives
  // gym-owner identity from this verified token, never from browser input.
  const user = firebaseAuth?.currentUser
  if (user) {
    const idToken = await user.getIdToken()
    headers.set('Authorization', `Bearer ${idToken}`)
  }
  return headers
}

async function requestError(response: Response): Promise<Error> {
  const raw = await response.text()
  let body: unknown = null
  if (raw) {
    try {
      body = JSON.parse(raw)
    } catch {
      body = raw
    }
  }

  const errorBody = body as ApiErrorBody | null
  const detail = errorBody?.detail
  const message = Array.isArray(detail)
    ? detail.map((item) => item.msg).filter(Boolean).join('; ')
    : typeof detail === 'string'
      ? detail
      : typeof errorBody?.message === 'string'
        ? errorBody.message
        : `Request failed with HTTP ${response.status}`
  return new Error(message)
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    const headers = await buildHeaders(init, 'application/json')
    response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers })
  } catch (error) {
    if (error instanceof Error && error.message.includes('Firebase')) throw error
    throw new Error('Cannot reach the GymDashboard API. Confirm that FastAPI is running at the configured API URL.')
  }

  if (!response.ok) throw await requestError(response)
  if (response.status === 204) return null as T
  const raw = await response.text()
  if (!raw) return null as T
  try {
    return JSON.parse(raw) as T
  } catch {
    throw new Error('The GymDashboard API returned an unexpected response.')
  }
}

export async function apiBlobRequest(path: string, init: RequestInit = {}): Promise<Blob> {
  let response: Response
  try {
    const headers = await buildHeaders(init, 'image/webp')
    response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers })
  } catch (error) {
    if (error instanceof Error && error.message.includes('Firebase')) throw error
    throw new Error('Cannot reach the GymDashboard API. Confirm that FastAPI is running at the configured API URL.')
  }

  if (!response.ok) throw await requestError(response)
  return response.blob()
}
