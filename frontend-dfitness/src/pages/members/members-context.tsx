import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type Dispatch,
  type ReactNode,
  type SetStateAction,
} from 'react'
import type { Member, MemberFormValues } from './types'
import { deleteMemberPhoto, fetchAllMembers, patchMember, postMember, postMemberArchive, uploadMemberPhoto, type MemberPhotoResult } from './members-api'

type MembersContextValue = {
  members: Member[]
  setMembers: Dispatch<SetStateAction<Member[]>>
  isLoading: boolean
  loadError: string | null
  refreshMembers: () => Promise<void>
  createMember: (values: MemberFormValues) => Promise<Member>
  updateMember: (id: string, values: MemberFormValues) => Promise<Member>
  archiveMember: (id: string) => Promise<Member>
  restoreMember: (id: string) => Promise<Member>
  uploadPhoto: (id: string, file: File) => Promise<void>
  removePhoto: (id: string) => Promise<void>
}

const MembersContext = createContext<MembersContextValue | null>(null)

export function MembersProvider({ children }: { children: ReactNode }) {
  const [members, setMembers] = useState<Member[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)

  const refreshMembers = useCallback(async () => {
    setIsLoading(true)
    setLoadError(null)
    try {
      const result = await fetchAllMembers()
      setMembers(result)
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : 'Unable to load members.'
      setLoadError(message)
      throw cause
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    void refreshMembers().catch(() => undefined)
  }, [refreshMembers])

  const createMember = useCallback(async (values: MemberFormValues) => {
    const created = await postMember(values)
    setMembers((current) => [created, ...current.filter((item) => item.id !== created.id)])
    return created
  }, [])

  const updateMember = useCallback(async (id: string, values: MemberFormValues) => {
    const updated = await patchMember(id, values)
    setMembers((current) => current.map((item) => item.id === id ? { ...item, ...updated, membership: item.membership, payments: item.payments } : item))
    return updated
  }, [])

  const archiveMember = useCallback(async (id: string) => {
    const updated = await postMemberArchive(id, false)
    setMembers((current) => current.map((item) => item.id === id ? { ...item, ...updated, membership: item.membership, payments: item.payments } : item))
    return updated
  }, [])

  const restoreMember = useCallback(async (id: string) => {
    const updated = await postMemberArchive(id, true)
    setMembers((current) => current.map((item) => item.id === id ? { ...item, ...updated, membership: item.membership, payments: item.payments } : item))
    return updated
  }, [])


  const uploadPhoto = useCallback(async (id: string, file: File) => {
    const result: MemberPhotoResult = await uploadMemberPhoto(id, file)
    setMembers((current) => current.map((item) => item.id === id ? {
      ...item,
      photoPath: result.photo_path,
      photoSizeBytes: result.photo_size_bytes,
      photoUpdatedAt: result.photo_updated_at,
    } : item))
  }, [])

  const removePhoto = useCallback(async (id: string) => {
    await deleteMemberPhoto(id)
    setMembers((current) => current.map((item) => item.id === id ? {
      ...item,
      photoPath: null,
      photoSizeBytes: null,
      photoUpdatedAt: null,
    } : item))
  }, [])

  const value = useMemo(() => ({
    members,
    setMembers,
    isLoading,
    loadError,
    refreshMembers,
    createMember,
    updateMember,
    archiveMember,
    restoreMember,
    uploadPhoto,
    removePhoto,
  }), [members, isLoading, loadError, refreshMembers, createMember, updateMember, archiveMember, restoreMember, uploadPhoto, removePhoto])

  return <MembersContext.Provider value={value}>{children}</MembersContext.Provider>
}

export function useMembers() {
  const context = useContext(MembersContext)
  if (!context) throw new Error('useMembers must be used within MembersProvider')
  return context
}
