import { apiRequest } from '@/lib/api'
import type { CreateMembershipInput, GymMembership } from './types'

type ApiMembership = {
  id: string
  member_id: string
  plan_id: string
  plan_name: string
  duration_value: number
  duration_unit: GymMembership['durationUnit']
  // The database column is `price`; its monetary value is in paise.
  price: number | string
  start_date: string
  end_date: string | null
  status: GymMembership['status']
  overlap_acknowledged: boolean
  paid_at: string | null
  cancelled_at: string | null
  cancellation_reason: string | null
  notes: string | null
  created_by: string | null
  created_at: string
  updated_at: string
}

type ApiMembershipList = {
  items: ApiMembership[]
  total: number
  page: number
  page_size: number
  pages: number
}

type ApiMembershipCreate = {
  member_id: string
  plan_id: string
  start_date: string
  overlap_acknowledged: boolean
  notes: string | null
}

export function fromApiMembership(item: ApiMembership): GymMembership {
  return {
    id: item.id,
    memberId: item.member_id,
    planId: item.plan_id,
    planName: item.plan_name,
    durationValue: item.duration_value,
    durationUnit: item.duration_unit,
    pricePaise: Number(item.price),
    startDate: item.start_date,
    // New API-created memberships always have an end date. The fallback only
    // protects the UI from any older manually inserted row with a null value.
    endDate: item.end_date ?? item.start_date,
    status: item.status,
    overlapAcknowledged: item.overlap_acknowledged,
    paidAt: item.paid_at,
    cancelledAt: item.cancelled_at,
    cancellationReason: item.cancellation_reason,
    notes: item.notes ?? '',
    createdAt: item.created_at,
    updatedAt: item.updated_at,
  }
}

function toApiCreate(input: CreateMembershipInput): ApiMembershipCreate {
  return {
    member_id: input.memberId,
    plan_id: input.planId,
    start_date: input.startDate,
    overlap_acknowledged: input.overlapAcknowledged,
    notes: input.notes.trim() || null,
  }
}

export async function fetchAllMemberships(): Promise<GymMembership[]> {
  const pageSize = 100
  const firstPage = await apiRequest<ApiMembershipList>(`/memberships?page=1&page_size=${pageSize}`)
  const rows = [...firstPage.items]

  for (let page = 2; page <= firstPage.pages; page += 1) {
    const nextPage = await apiRequest<ApiMembershipList>(`/memberships?page=${page}&page_size=${pageSize}`)
    rows.push(...nextPage.items)
  }

  return rows.map(fromApiMembership)
}

export async function postMembership(input: CreateMembershipInput): Promise<GymMembership> {
  const result = await apiRequest<ApiMembership>('/memberships', {
    method: 'POST',
    body: JSON.stringify(toApiCreate(input)),
  })
  return fromApiMembership(result)
}

export async function postMembershipCancellation(id: string, reason: string): Promise<GymMembership> {
  const result = await apiRequest<ApiMembership>(`/memberships/${encodeURIComponent(id)}/cancel`, {
    method: 'POST',
    body: JSON.stringify({ reason: reason.trim() || null }),
  })
  return fromApiMembership(result)
}
