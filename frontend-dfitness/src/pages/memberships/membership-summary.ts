import type { Member, MemberMembership } from '@/pages/members/types'
import { formatPlanDuration } from '@/pages/plans/types'
import type { GymMembership } from './types'

function toMemberMembership(membership: GymMembership): MemberMembership {
  return {
    id: membership.id,
    planName: membership.planName,
    durationLabel: formatPlanDuration(membership.durationValue, membership.durationUnit),
    startDate: membership.startDate,
    endDate: membership.endDate,
    pricePaise: membership.pricePaise,
    status: membership.status,
  }
}

function sameMemberMembership(
  left: MemberMembership | null,
  right: MemberMembership | null,
): boolean {
  if (left === right) return true
  if (!left || !right) return false
  return left.id === right.id &&
    left.planName === right.planName &&
    left.durationLabel === right.durationLabel &&
    left.startDate === right.startDate &&
    left.endDate === right.endDate &&
    left.pricePaise === right.pricePaise &&
    left.status === right.status
}

/**
 * Build the member-facing summary from persisted membership records.
 * The most recently created membership is shown on the member profile,
 * while the full membership history remains in the Memberships module.
 */
export function mergeLatestMembershipsIntoMembers(
  members: Member[],
  memberships: GymMembership[],
): Member[] {
  const latestByMember = new Map<string, GymMembership>()
  const ordered = [...memberships].sort((left, right) => {
    const timeDifference = Date.parse(right.createdAt) - Date.parse(left.createdAt)
    return timeDifference || right.id.localeCompare(left.id)
  })

  for (const membership of ordered) {
    if (!latestByMember.has(membership.memberId)) {
      latestByMember.set(membership.memberId, membership)
    }
  }

  let changed = false
  const merged = members.map((member) => {
    const latest = latestByMember.get(member.id)
    const summary = latest ? toMemberMembership(latest) : null
    if (sameMemberMembership(member.membership, summary)) return member
    changed = true
    return { ...member, membership: summary }
  })

  return changed ? merged : members
}
