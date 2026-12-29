import { apiRequest } from '@/lib/api'

export type OverviewData = {
  asOfDate: string
  totalMembers: number
  activeMemberships: number
  monthlyCollectionsPaise: number
  expiringIn7Days: number
  membershipHealth: {
    active: number
    pendingPayment: number
    other: number
    total: number
  }
  revenueBuckets: Array<{
    label: string
    monthStart: string
    revenuePaise: number
  }>
  upcomingExpiries: Array<{
    id: string
    memberId: string
    memberName: string
    planName: string
    endDate: string
    daysRemaining: number
  }>
  recentMembers: Array<{
    id: string
    fullName: string
    goals: string[]
    createdAt: string
  }>
}

type ApiOverview = {
  as_of_date: string
  total_members: number
  active_memberships: number
  monthly_collections_paise: number | string
  expiring_in_7_days: number
  membership_health: {
    active: number
    pending_payment: number
    other: number
    total: number
  }
  revenue_buckets: Array<{
    label: string
    month_start: string
    revenue_paise: number | string
  }>
  upcoming_expiries: Array<{
    id: string
    member_id: string
    member_name: string
    plan_name: string
    end_date: string
    days_remaining: number
  }>
  recent_members: Array<{
    id: string
    full_name: string
    goals: string[]
    created_at: string
  }>
}

export async function fetchOverview(): Promise<OverviewData> {
  const response = await apiRequest<ApiOverview>('/overview/summary')
  return {
    asOfDate: response.as_of_date,
    totalMembers: response.total_members,
    activeMemberships: response.active_memberships,
    monthlyCollectionsPaise: Number(response.monthly_collections_paise),
    expiringIn7Days: response.expiring_in_7_days,
    membershipHealth: {
      active: response.membership_health.active,
      pendingPayment: response.membership_health.pending_payment,
      other: response.membership_health.other,
      total: response.membership_health.total,
    },
    revenueBuckets: response.revenue_buckets.map((bucket) => ({
      label: bucket.label,
      monthStart: bucket.month_start,
      revenuePaise: Number(bucket.revenue_paise),
    })),
    upcomingExpiries: response.upcoming_expiries.map((item) => ({
      id: item.id,
      memberId: item.member_id,
      memberName: item.member_name,
      planName: item.plan_name,
      endDate: item.end_date,
      daysRemaining: item.days_remaining,
    })),
    recentMembers: response.recent_members.map((item) => ({
      id: item.id,
      fullName: item.full_name,
      goals: item.goals,
      createdAt: item.created_at,
    })),
  }
}
