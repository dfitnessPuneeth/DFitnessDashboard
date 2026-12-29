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
import { mergeLatestMembershipsIntoMembers } from './membership-summary'
import { fetchAllMemberships, postMembership, postMembershipCancellation } from './memberships-api'
import type { CreateMembershipInput, GymMembership } from './types'

type MembershipsContextValue = {
  memberships: GymMembership[]
  isLoading: boolean
  loadError: string | null
  refreshMemberships: () => Promise<void>
  createMembership: (input: CreateMembershipInput) => Promise<GymMembership>
  cancelMembership: (id: string, reason: string) => Promise<GymMembership>
}

const MembershipsContext = createContext<MembershipsContextValue | null>(null)

export function MembershipsProvider({ children }: { children: ReactNode }) {
  const [memberships, setMemberships] = useState<GymMembership[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)
  const { members, setMembers, isLoading: membersAreLoading } = useMembers()

  const refreshMemberships = useCallback(async () => {
    setIsLoading(true)
    setLoadError(null)
    try {
      const result = await fetchAllMemberships()
      setMemberships(result)
      // Synchronize immediately when possible; the effect below retries after
      // MembersProvider finishes loading if this request resolves first.
      setMembers((current) => mergeLatestMembershipsIntoMembers(current, result))
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : 'Unable to load memberships.'
      setLoadError(message)
      throw cause
    } finally {
      setIsLoading(false)
    }
  }, [setMembers])

  useEffect(() => {
    void refreshMemberships().catch(() => undefined)
  }, [refreshMemberships])

  const createMembership = useCallback(async (input: CreateMembershipInput) => {
    const created = await postMembership(input)
    const nextMemberships = [created, ...memberships.filter((item) => item.id !== created.id)]
    setMemberships(nextMemberships)
    setMembers((current) => mergeLatestMembershipsIntoMembers(current, nextMemberships))
    return created
  }, [memberships, setMembers])

  const cancelMembership = useCallback(async (id: string, reason: string) => {
    const cancelled = await postMembershipCancellation(id, reason)
    const nextMemberships = memberships.map((item) => item.id === id ? cancelled : item)
    setMemberships(nextMemberships)
    setMembers((current) => mergeLatestMembershipsIntoMembers(current, nextMemberships))
    return cancelled
  }, [memberships, setMembers])

  // Keep member-facing summaries synchronized with persisted memberships.
  // `members` is a dependency intentionally: MembersProvider loads independently,
  // so this effect must rerun if member data arrives after membership data.
  useEffect(() => {
    if (isLoading || membersAreLoading) return

    setMembers((current) => mergeLatestMembershipsIntoMembers(current, memberships))
  }, [isLoading, memberships, members, membersAreLoading, setMembers])

  const value = useMemo(() => ({
    memberships,
    isLoading,
    loadError,
    refreshMemberships,
    createMembership,
    cancelMembership,
  }), [memberships, isLoading, loadError, refreshMemberships, createMembership, cancelMembership])

  return <MembershipsContext.Provider value={value}>{children}</MembershipsContext.Provider>
}

export function useMemberships() {
  const context = useContext(MembershipsContext)
  if (!context) {
    throw new Error('useMemberships must be used within MembershipsProvider')
  }
  return context
}
