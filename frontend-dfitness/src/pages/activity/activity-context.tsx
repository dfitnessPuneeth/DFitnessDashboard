import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { fetchActivity } from './activity-api'
import type { GymActivity } from './types'

type ActivityContextValue = {
  activity: GymActivity[]
  total: number
  loading: boolean
  loadingMore: boolean
  error: string | null
  hasMore: boolean
  loadMore: () => Promise<void>
  refresh: () => void
}

const ActivityContext = createContext<ActivityContextValue | null>(null)
const PAGE_SIZE = 50

export function ActivityProvider({ children }: { children: ReactNode }) {
  const [activity, setActivity] = useState<GymActivity[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(0)
  const [pages, setPages] = useState(0)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let active = true
    setLoading(true)
    setError(null)
    fetchActivity(1, PAGE_SIZE)
      .then((result) => {
        if (!active) return
        setActivity(result.items)
        setTotal(result.total)
        setPage(result.page)
        setPages(result.pages)
      })
      .catch((cause: unknown) => {
        if (active) setError(cause instanceof Error ? cause.message : 'Unable to load activity log.')
      })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [refreshKey])

  const loadMore = useCallback(async () => {
    if (loadingMore || loading || page >= pages) return
    setLoadingMore(true)
    setError(null)
    try {
      const result = await fetchActivity(page + 1, PAGE_SIZE)
      setActivity((current) => [...current, ...result.items])
      setPage(result.page)
      setPages(result.pages)
      setTotal(result.total)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to load more activity.')
    } finally {
      setLoadingMore(false)
    }
  }, [loadingMore, loading, page, pages])

  const value = useMemo(() => ({
    activity, total, loading, loadingMore, error, hasMore: page < pages,
    loadMore, refresh: () => setRefreshKey((key) => key + 1),
  }), [activity, total, loading, loadingMore, error, page, pages, loadMore])

  return <ActivityContext.Provider value={value}>{children}</ActivityContext.Provider>
}

export function useActivity() {
  const context = useContext(ActivityContext)
  if (!context) throw new Error('useActivity must be used within ActivityProvider')
  return context
}
