import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { useMembers } from '@/pages/members/members-context'
import type { MemberPayment } from '@/pages/members/types'
import { useMemberships } from '@/pages/memberships/memberships-context'
import { fetchAllPayments, postCancelPendingPayment, postPayment } from './payments-api'
import type { CreatePaymentInput, GymPayment } from './types'

type PaymentsContextValue = {
  payments: GymPayment[]
  isLoading: boolean
  loadError: string | null
  refreshPayments: () => Promise<void>
  createPayment: (input: CreatePaymentInput) => Promise<GymPayment>
  cancelPendingPayment: (id: string, reason?: string) => Promise<GymPayment>
}

const PaymentsContext = createContext<PaymentsContextValue | null>(null)

function toMemberPayment(payment: GymPayment): MemberPayment {
  return {
    id: payment.id,
    amountPaise: payment.amountPaise,
    method: payment.method,
    status: payment.status,
    paidAt: payment.paidAt,
    reference: payment.reference,
  }
}

function samePayments(left: MemberPayment[], right: MemberPayment[]): boolean {
  if (left.length !== right.length) return false
  return left.every((item, index) => {
    const other = right[index]
    return item.id === other.id &&
      item.amountPaise === other.amountPaise &&
      item.method === other.method &&
      item.status === other.status &&
      item.paidAt === other.paidAt &&
      item.reference === other.reference
  })
}

export function PaymentsProvider({ children }: { children: ReactNode }) {
  const [payments, setPayments] = useState<GymPayment[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)
  const { setMembers, isLoading: membersAreLoading } = useMembers()
  const {
    memberships,
    isLoading: membershipsAreLoading,
    refreshMemberships,
  } = useMemberships()

  const refreshPayments = useCallback(async () => {
    setIsLoading(true)
    setLoadError(null)
    try {
      const result = await fetchAllPayments()
      setPayments(result)
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : 'Unable to load payments.'
      setLoadError(message)
      throw cause
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    void refreshPayments().catch(() => undefined)
  }, [refreshPayments])

  const createPayment = useCallback(async (input: CreatePaymentInput) => {
    const created = await postPayment(input)
    setPayments((current) => [created, ...current.filter((item) => item.id !== created.id)])

    // Offline records are marked succeeded by the backend in the same transaction
    // that marks the membership paid. Reload memberships to reflect persisted state.
    if (created.status === 'succeeded') {
      // Payment and membership were committed atomically by the API. A refresh
      // failure must not make the form report that the already-saved payment failed.
      await refreshMemberships().catch(() => undefined)
    }
    return created
  }, [refreshMemberships])

  const cancelPendingPayment = useCallback(async (id: string, reason = '') => {
    const cancelled = await postCancelPendingPayment(id, reason)
    setPayments((current) => current.map((item) => item.id === id ? cancelled : item))
    return cancelled
  }, [])

  // Payment history shown on the Member Profile is derived from persisted payment
  // records and their membership relationship. It is never an independent data source.
  useEffect(() => {
    if (isLoading || membersAreLoading || membershipsAreLoading) return

    const membershipById = new Map(memberships.map((item) => [item.id, item] as const))
    const paymentsByMember = new Map<string, MemberPayment[]>()
    for (const payment of payments) {
      const membership = membershipById.get(payment.membershipId)
      if (!membership) continue
      const rows = paymentsByMember.get(membership.memberId) ?? []
      rows.push(toMemberPayment(payment))
      paymentsByMember.set(membership.memberId, rows)
    }

    for (const rows of paymentsByMember.values()) {
      rows.sort((a, b) => (b.paidAt ?? '').localeCompare(a.paidAt ?? ''))
    }

    setMembers((current) => {
      let changed = false
      const next = current.map((member) => {
        const summary = paymentsByMember.get(member.id) ?? []
        if (samePayments(member.payments, summary)) return member
        changed = true
        return { ...member, payments: summary }
      })
      return changed ? next : current
    })
  }, [isLoading, membersAreLoading, membershipsAreLoading, memberships, payments, setMembers])

  const value = useMemo(() => ({
    payments,
    isLoading,
    loadError,
    refreshPayments,
    createPayment,
    cancelPendingPayment,
  }), [payments, isLoading, loadError, refreshPayments, createPayment, cancelPendingPayment])

  return <PaymentsContext.Provider value={value}>{children}</PaymentsContext.Provider>
}

export function usePayments() {
  const context = useContext(PaymentsContext)
  if (!context) throw new Error('usePayments must be used within PaymentsProvider')
  return context
}
