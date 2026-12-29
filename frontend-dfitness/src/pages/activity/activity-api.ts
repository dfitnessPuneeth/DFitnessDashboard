import { apiRequest } from '@/lib/api'
import type { GymActivity, ActivityAction, ActivityEntityType } from './types'

type ApiActivity = {
  id: number
  entity_type: ActivityEntityType
  entity_id: string
  action: ActivityAction
  summary: string
  old_values: Record<string, unknown> | null
  new_values: Record<string, unknown> | null
  created_at: string
}

type ApiActivityList = {
  items: ApiActivity[]
  total: number
  page: number
  page_size: number
  pages: number
}

export type ActivityPageResult = {
  items: GymActivity[]
  total: number
  page: number
  pages: number
}

export async function fetchActivity(page = 1, pageSize = 50): Promise<ActivityPageResult> {
  const response = await apiRequest<ApiActivityList>(`/activity?page=${page}&page_size=${pageSize}`)
  return {
    items: response.items.map((item) => ({
      id: String(item.id),
      entityType: item.entity_type,
      entityId: item.entity_id,
      action: item.action,
      summary: item.summary,
      oldValues: item.old_values,
      newValues: item.new_values,
      createdAt: item.created_at,
    })),
    total: response.total,
    page: response.page,
    pages: response.pages,
  }
}
