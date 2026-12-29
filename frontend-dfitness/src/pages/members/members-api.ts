import { apiBlobRequest, apiRequest } from '@/lib/api'
import type { Gender, Member, MemberFormValues, WorkoutGoal } from './types'

type ApiMember = {
  id: string
  full_name: string
  phone: string
  email: string | null
  date_of_birth: string | null
  gender: Gender | null
  height_cm: number | string | null
  weight_kg: number | string | null
  goals: WorkoutGoal[]
  address: string | null
  emergency_contact_name: string | null
  emergency_contact_phone: string | null
  emergency_contact_relation: string | null
  photo_path: string | null
  photo_content_type: string | null
  photo_size_bytes: number | null
  photo_updated_at: string | null
  health_notes: string | null
  health_consent_at: string | null
  whatsapp_opt_in: boolean
  whatsapp_opt_in_at: string | null
  archived_at: string | null
  created_at: string
  updated_at: string
}

type ApiMemberList = {
  items: ApiMember[]
  total: number
  page: number
  page_size: number
  pages: number
  archive_status: 'active' | 'archived' | 'all'
}

type ApiMemberPayload = {
  full_name: string
  phone: string
  email: string | null
  date_of_birth: string | null
  gender: Gender | null
  height_cm: number | null
  weight_kg: number | null
  goals: WorkoutGoal[]
  address: string | null
  emergency_contact_name: string | null
  emergency_contact_phone: string | null
  emergency_contact_relation: string | null
  health_notes: string | null
  health_consent: boolean
  whatsapp_opt_in: boolean
}

export function fromApiMember(item: ApiMember): Member {
  return {
    id: item.id,
    fullName: item.full_name,
    phone: item.phone,
    email: item.email ?? '',
    dateOfBirth: item.date_of_birth ?? '',
    gender: item.gender ?? '',
    heightCm: item.height_cm === null ? null : Number(item.height_cm),
    weightKg: item.weight_kg === null ? null : Number(item.weight_kg),
    goals: item.goals ?? [],
    address: item.address ?? '',
    emergencyContactName: item.emergency_contact_name ?? '',
    emergencyContactPhone: item.emergency_contact_phone ?? '',
    emergencyContactRelation: item.emergency_contact_relation ?? '',
    photoPath: item.photo_path,
    photoSizeBytes: item.photo_size_bytes,
    photoUpdatedAt: item.photo_updated_at,
    healthNotes: item.health_notes ?? '',
    healthConsentAt: item.health_consent_at,
    whatsappOptIn: item.whatsapp_opt_in,
    whatsappOptInAt: item.whatsapp_opt_in_at,
    archivedAt: item.archived_at,
    joinedAt: new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }).format(new Date(item.created_at)),
    // Memberships and payments are connected by their own API modules later.
    membership: null,
    payments: [],
  }
}

export function toApiMemberPayload(values: MemberFormValues): ApiMemberPayload {
  return {
    full_name: values.fullName.trim(),
    phone: values.phone,
    email: values.email.trim() || null,
    date_of_birth: values.dateOfBirth || null,
    gender: values.gender || null,
    height_cm: values.heightCm ? Number(values.heightCm) : null,
    weight_kg: values.weightKg ? Number(values.weightKg) : null,
    goals: values.goals,
    address: values.address.trim() || null,
    emergency_contact_name: values.emergencyContactName.trim() || null,
    emergency_contact_phone: values.emergencyContactPhone || null,
    emergency_contact_relation: values.emergencyContactRelation.trim() || null,
    health_notes: values.healthConsent && values.healthNotes.trim() ? values.healthNotes.trim() : null,
    health_consent: values.healthConsent,
    whatsapp_opt_in: values.whatsappOptIn,
  }
}

export async function fetchAllMembers(): Promise<Member[]> {
  const pageSize = 100
  const firstPage = await apiRequest<ApiMemberList>(`/members?archive_status=all&page=1&page_size=${pageSize}`)
  const rows = [...firstPage.items]

  for (let page = 2; page <= firstPage.pages; page += 1) {
    const nextPage = await apiRequest<ApiMemberList>(`/members?archive_status=all&page=${page}&page_size=${pageSize}`)
    rows.push(...nextPage.items)
  }

  return rows.map(fromApiMember)
}

export async function postMember(values: MemberFormValues): Promise<Member> {
  const result = await apiRequest<ApiMember>('/members', {
    method: 'POST',
    body: JSON.stringify(toApiMemberPayload(values)),
  })
  return fromApiMember(result)
}

export async function patchMember(id: string, values: MemberFormValues): Promise<Member> {
  const result = await apiRequest<ApiMember>(`/members/${encodeURIComponent(id)}`, {
    method: 'PATCH',
    body: JSON.stringify(toApiMemberPayload(values)),
  })
  return fromApiMember(result)
}

export async function postMemberArchive(id: string, restore = false): Promise<Member> {
  const action = restore ? 'restore' : 'archive'
  const result = await apiRequest<ApiMember>(`/members/${encodeURIComponent(id)}/${action}`, { method: 'POST' })
  return fromApiMember(result)
}


export type MemberPhotoResult = {
  photo_path: string
  photo_content_type: string
  photo_size_bytes: number
  photo_updated_at: string
}

export async function uploadMemberPhoto(memberId: string, file: File): Promise<MemberPhotoResult> {
  const body = new FormData()
  body.append('file', file, file.name || 'member-photo')
  return apiRequest<MemberPhotoResult>(`/members/${encodeURIComponent(memberId)}/photo`, {
    method: 'PUT',
    body,
  })
}

export async function fetchMemberPhoto(memberId: string): Promise<Blob> {
  return apiBlobRequest(`/members/${encodeURIComponent(memberId)}/photo`)
}

export async function deleteMemberPhoto(memberId: string): Promise<void> {
  await apiRequest<null>(`/members/${encodeURIComponent(memberId)}/photo`, { method: 'DELETE' })
}
