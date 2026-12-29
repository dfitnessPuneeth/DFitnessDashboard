import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import type { GymPlan, GymPlanInput } from './types'
import { fetchAllPlans, patchPlan, postPlan } from './plans-api'

type PlansContextValue = {
  plans: GymPlan[]
  isLoading: boolean
  loadError: string | null
  refreshPlans: () => Promise<void>
  createPlan: (input: GymPlanInput) => Promise<GymPlan>
  updatePlan: (id: string, input: GymPlanInput) => Promise<GymPlan>
  setPlanActive: (id: string, isActive: boolean) => Promise<GymPlan>
}

const PlansContext = createContext<PlansContextValue | null>(null)

export function PlansProvider({ children }: { children: ReactNode }) {
  const [plans, setPlans] = useState<GymPlan[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)

  const refreshPlans = useCallback(async () => {
    setIsLoading(true)
    setLoadError(null)
    try {
      const result = await fetchAllPlans()
      setPlans(result)
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : 'Unable to load plans.'
      setLoadError(message)
      throw cause
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    void refreshPlans().catch(() => undefined)
  }, [refreshPlans])

  const createPlan = useCallback(async (input: GymPlanInput) => {
    const created = await postPlan(input)
    setPlans((current) => [created, ...current.filter((item) => item.id !== created.id)])
    return created
  }, [])

  const updatePlan = useCallback(async (id: string, input: GymPlanInput) => {
    const updated = await patchPlan(id, input)
    setPlans((current) => current.map((item) => item.id === id ? updated : item))
    return updated
  }, [])

  const setPlanActive = useCallback(async (id: string, isActive: boolean) => {
    const updated = await patchPlan(id, { isActive })
    setPlans((current) => current.map((item) => item.id === id ? updated : item))
    return updated
  }, [])

  const value = useMemo(() => ({
    plans,
    isLoading,
    loadError,
    refreshPlans,
    createPlan,
    updatePlan,
    setPlanActive,
  }), [plans, isLoading, loadError, refreshPlans, createPlan, updatePlan, setPlanActive])

  return <PlansContext.Provider value={value}>{children}</PlansContext.Provider>
}

export function usePlans() {
  const context = useContext(PlansContext)
  if (!context) {
    throw new Error('usePlans must be used within PlansProvider')
  }
  return context
}
