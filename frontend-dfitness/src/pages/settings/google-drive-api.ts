import { apiRequest } from '@/lib/api'

export type GoogleDriveStatus = {
  connected: boolean
  account_email: string | null
  folder_name: string | null
  connected_at: string | null
}

type GoogleDriveConnectResponse = {
  authorization_url: string
}

export function fetchGoogleDriveStatus(): Promise<GoogleDriveStatus> {
  return apiRequest<GoogleDriveStatus>('/integrations/google-drive/status')
}

export function beginGoogleDriveConnection(): Promise<GoogleDriveConnectResponse> {
  return apiRequest<GoogleDriveConnectResponse>('/integrations/google-drive/connect', {
    method: 'POST',
  })
}
