import { apiRequest } from '@/lib/api'
import type { GymReminder, ReminderStatus } from './types'

type ApiReminder = {
  id: string
  membership_id: string
  reminder_date: string
  phone: string
  template_name: string | null
  provider: string | null
  provider_message_id: string | null
  status: ReminderStatus
  attempts: number
  last_attempt_at: string | null
  sent_at: string | null
  delivered_at: string | null
  failure_reason: string | null
  skip_reason: string | null
  created_at: string
  updated_at: string
}

type ApiReminderList = {
  items: ApiReminder[]
  total: number
  page: number
  page_size: number
  pages: number
}

function fromApiReminder(item: ApiReminder): GymReminder {
  return {
    id: item.id,
    membershipId: item.membership_id,
    reminderDate: item.reminder_date,
    phone: item.phone,
    templateName: item.template_name,
    provider: item.provider,
    providerMessageId: item.provider_message_id,
    status: item.status,
    attempts: item.attempts,
    lastAttemptAt: item.last_attempt_at,
    sentAt: item.sent_at,
    deliveredAt: item.delivered_at,
    failureReason: item.failure_reason,
    skipReason: item.skip_reason,
    createdAt: item.created_at,
    updatedAt: item.updated_at,
  }
}

export async function fetchAllReminders(): Promise<GymReminder[]> {
  await apiRequest<{ created: number; eligible_memberships: number }>('/reminders/sync', { method: 'POST' })
  const pageSize = 100
  const first = await apiRequest<ApiReminderList>(`/reminders?page=1&page_size=${pageSize}`)
  const items = [...first.items]
  for (let page = 2; page <= first.pages; page += 1) {
    const next = await apiRequest<ApiReminderList>(`/reminders?page=${page}&page_size=${pageSize}`)
    items.push(...next.items)
  }
  return items.map(fromApiReminder)
}

export async function patchReminderDate(id: string, reminderDate: string): Promise<GymReminder> {
  const result = await apiRequest<ApiReminder>(`/reminders/${encodeURIComponent(id)}/reschedule`, {
    method: 'PATCH',
    body: JSON.stringify({ reminder_date: reminderDate }),
  })
  return fromApiReminder(result)
}

export async function postSkipReminder(id: string, reason: string): Promise<GymReminder> {
  const result = await apiRequest<ApiReminder>(`/reminders/${encodeURIComponent(id)}/skip`, {
    method: 'POST',
    body: JSON.stringify({ reason }),
  })
  return fromApiReminder(result)
}

export async function postQueueReminder(id: string): Promise<GymReminder> {
  const result = await apiRequest<ApiReminder>(`/reminders/${encodeURIComponent(id)}/queue`, { method: 'POST' })
  return fromApiReminder(result)
}
