import { apiRequest } from '@/lib/api'
import type { GymPlan, GymPlanInput, PlanDurationUnit } from './types'

type ApiPlan = {
  id: string
  name: string
  description: string | null
  duration_value: number
  duration_unit: PlanDurationUnit
  price_paise: number
  is_active: boolean
  created_at: string
  updated_at: string
}

type ApiPlanList = {
  items: ApiPlan[]
  total: number
  page: number
  page_size: number
  pages: number
}

type ApiPlanPayload = {
  name: string
  description: string | null
  duration_value: number
  duration_unit: PlanDurationUnit
  price_paise: number
  is_active: boolean
}

function fromApiPlan(item: ApiPlan): GymPlan {
  return {
    id: item.id,
    name: item.name,
    description: item.description,
    durationValue: item.duration_value,
    durationUnit: item.duration_unit,
    pricePaise: Number(item.price_paise),
    isActive: item.is_active,
    createdAt: item.created_at,
    updatedAt: item.updated_at,
  }
}

function toApiPlanPayload(input: GymPlanInput): ApiPlanPayload {
  return {
    name: input.name.trim(),
    description: input.description?.trim() || null,
    duration_value: input.durationValue,
    duration_unit: input.durationUnit,
    price_paise: input.pricePaise,
    is_active: input.isActive,
  }
}

export async function fetchAllPlans(): Promise<GymPlan[]> {
  const pageSize = 100
  const firstPage = await apiRequest<ApiPlanList>(`/plans?page=1&page_size=${pageSize}`)
  const rows = [...firstPage.items]

  for (let page = 2; page <= firstPage.pages; page += 1) {
    const nextPage = await apiRequest<ApiPlanList>(`/plans?page=${page}&page_size=${pageSize}`)
    rows.push(...nextPage.items)
  }

  return rows.map(fromApiPlan)
}

export async function postPlan(input: GymPlanInput): Promise<GymPlan> {
  const result = await apiRequest<ApiPlan>('/plans', {
    method: 'POST',
    body: JSON.stringify(toApiPlanPayload(input)),
  })
  return fromApiPlan(result)
}

export async function patchPlan(id: string, input: Partial<GymPlanInput>): Promise<GymPlan> {
  const payload: Record<string, unknown> = {}
  if (input.name !== undefined) payload.name = input.name.trim()
  if (input.description !== undefined) payload.description = input.description?.trim() || null
  if (input.durationValue !== undefined) payload.duration_value = input.durationValue
  if (input.durationUnit !== undefined) payload.duration_unit = input.durationUnit
  if (input.pricePaise !== undefined) payload.price_paise = input.pricePaise
  if (input.isActive !== undefined) payload.is_active = input.isActive

  const result = await apiRequest<ApiPlan>(`/plans/${encodeURIComponent(id)}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
  return fromApiPlan(result)
}
