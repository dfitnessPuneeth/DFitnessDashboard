import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { useDashboardNavigation } from '@/components/watermelon/capitalio-dashboard/components/capitalio/navigation'
import { fetchAllNotifications, patchNotificationRead, postMarkAllNotificationsRead } from './notifications-api'
import type { OwnerNotification } from './types'

type NotificationsContextValue = {
  notifications: OwnerNotification[]
  isLoading: boolean
  loadError: string | null
  actionError: string | null
  refreshNotifications: () => Promise<void>
  markAsRead: (id: string) => Promise<void>
  markAllAsRead: () => Promise<void>
}

const NotificationsContext = createContext<NotificationsContextValue | null>(null)

export function NotificationsProvider({ children }: { children: ReactNode }) {
  const [notifications, setNotifications] = useState<OwnerNotification[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  const refreshNotifications = useCallback(async () => {
    setIsLoading(true)
    setLoadError(null)
    try {
      setNotifications(await fetchAllNotifications())
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : 'Unable to load notifications.'
      setLoadError(message)
      throw cause
    } finally {
      setIsLoading(false)
    }
  }, [])

  const { pathname } = useDashboardNavigation()

  useEffect(() => {
    if (pathname === '/notifications' || pathname.startsWith('/notifications/')) {
      void refreshNotifications().catch(() => undefined)
    }
  }, [pathname, refreshNotifications])

  const markAsRead = useCallback(async (id: string) => {
    setActionError(null)
    try {
      const updated = await patchNotificationRead(id)
      setNotifications((current) => current.map((item) => item.id === id ? updated : item))
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : 'Unable to mark notification as read.')
    }
  }, [])

  const markAllAsRead = useCallback(async () => {
    setActionError(null)
    try {
      await postMarkAllNotificationsRead()
      await refreshNotifications()
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : 'Unable to mark notifications as read.')
    }
  }, [refreshNotifications])

  const value = useMemo(
    () => ({ notifications, isLoading, loadError, actionError, refreshNotifications, markAsRead, markAllAsRead }),
    [notifications, isLoading, loadError, actionError, refreshNotifications, markAsRead, markAllAsRead],
  )

  return <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>
}

export function useNotifications() {
  const context = useContext(NotificationsContext)
  if (!context) throw new Error('useNotifications must be used within NotificationsProvider')
  return context
}
