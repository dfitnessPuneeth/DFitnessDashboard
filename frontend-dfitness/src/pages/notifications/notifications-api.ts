import { apiRequest } from '@/lib/api'
import type { NotificationType, OwnerNotification } from './types'

type ApiNotification = {
  id: string
  type: NotificationType
  title: string
  message: string
  member_id: string | null
  membership_id: string | null
  payment_id: string | null
  reminder_id: string | null
  read_at: string | null
  created_at: string
}

type ApiNotificationList = {
  items: ApiNotification[]
  total: number
  unread_total: number
  page: number
  page_size: number
  pages: number
}

function fromApiNotification(item: ApiNotification): OwnerNotification {
  return {
    id: item.id,
    type: item.type,
    title: item.title,
    message: item.message,
    memberId: item.member_id,
    membershipId: item.membership_id,
    paymentId: item.payment_id,
    reminderId: item.reminder_id,
    readAt: item.read_at,
    createdAt: item.created_at,
  }
}

export async function fetchAllNotifications(): Promise<OwnerNotification[]> {
  const pageSize = 100
  const first = await apiRequest<ApiNotificationList>(`/notifications?page=1&page_size=${pageSize}`)
  const items = [...first.items]
  for (let page = 2; page <= first.pages; page += 1) {
    const next = await apiRequest<ApiNotificationList>(`/notifications?page=${page}&page_size=${pageSize}`)
    items.push(...next.items)
  }
  return items.map(fromApiNotification)
}

export async function patchNotificationRead(id: string): Promise<OwnerNotification> {
  const result = await apiRequest<ApiNotification>(`/notifications/${encodeURIComponent(id)}/read`, { method: 'PATCH' })
  return fromApiNotification(result)
}

export async function postMarkAllNotificationsRead(): Promise<void> {
  await apiRequest<{ updated: number; read_at: string }>('/notifications/read-all', { method: 'POST' })
}
