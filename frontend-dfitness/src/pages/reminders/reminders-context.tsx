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
import { fetchAllReminders, patchReminderDate, postQueueReminder, postSkipReminder } from './reminders-api'
import type { GymReminder } from './types'

type RemindersContextValue = {
  reminders: GymReminder[]
  isLoading: boolean
  loadError: string | null
  refreshReminders: () => Promise<void>
  rescheduleReminder: (id: string, reminderDate: string) => Promise<void>
  queueReminder: (id: string) => Promise<void>
  skipReminder: (id: string, reason: string) => Promise<void>
}

const RemindersContext = createContext<RemindersContextValue | null>(null)

export function RemindersProvider({ children }: { children: ReactNode }) {
  const [reminders, setReminders] = useState<GymReminder[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)

  const refreshReminders = useCallback(async () => {
    setIsLoading(true)
    setLoadError(null)
    try {
      const loaded = await fetchAllReminders()
      setReminders(loaded)
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : 'Unable to load WhatsApp reminders.'
      setLoadError(message)
      throw cause
    } finally {
      setIsLoading(false)
    }
  }, [])

  const { pathname } = useDashboardNavigation()

  useEffect(() => {
    if (pathname === '/reminders' || pathname.startsWith('/reminders/')) {
      void refreshReminders().catch(() => undefined)
    }
  }, [pathname, refreshReminders])

  const rescheduleReminder = useCallback(async (id: string, reminderDate: string) => {
    const updated = await patchReminderDate(id, reminderDate)
    setReminders((current) => current.map((item) => item.id === id ? updated : item))
  }, [])

  const queueReminder = useCallback(async (id: string) => {
    const updated = await postQueueReminder(id)
    setReminders((current) => current.map((item) => item.id === id ? updated : item))
  }, [])

  const skipReminder = useCallback(async (id: string, reason: string) => {
    const updated = await postSkipReminder(id, reason)
    setReminders((current) => current.map((item) => item.id === id ? updated : item))
  }, [])

  const value = useMemo(
    () => ({ reminders, isLoading, loadError, refreshReminders, rescheduleReminder, queueReminder, skipReminder }),
    [reminders, isLoading, loadError, refreshReminders, rescheduleReminder, queueReminder, skipReminder],
  )

  return <RemindersContext.Provider value={value}>{children}</RemindersContext.Provider>
}

export function useReminders() {
  const context = useContext(RemindersContext)
  if (!context) throw new Error('useReminders must be used within RemindersProvider')
  return context
}
