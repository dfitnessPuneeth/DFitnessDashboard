import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type FormEvent,
  type ReactNode,
} from 'react'
import {
  createUserWithEmailAndPassword,
  GoogleAuthProvider,
  onAuthStateChanged,
  sendEmailVerification,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut as firebaseSignOut,
  updateProfile,
  type User,
} from 'firebase/auth'
import { ArrowRight, Dumbbell, KeyRound, LoaderCircle, LogIn, LogOut, Mail, ShieldCheck, UserRoundPlus } from 'lucide-react'
import { apiRequest } from '@/lib/api'
import { firebaseAuth, missingFirebaseConfig } from '@/lib/firebase'

type OwnerProfile = {
  id: string
  full_name: string
  email: string
  last_login_at: string | null
  created_at: string
}

type GymAuthValue = {
  user: User | null
  owner: OwnerProfile | null
  loading: boolean
  authError: string | null
  actionError: string | null
  notice: string | null
  signInEmail: (email: string, password: string) => Promise<void>
  signUpEmail: (fullName: string, email: string, password: string) => Promise<void>
  signInGoogle: () => Promise<void>
  signOut: () => Promise<void>
  resendVerification: () => Promise<void>
  refreshOwner: () => Promise<void>
  sendPasswordReset: (email: string) => Promise<void>
}

const GymAuthContext = createContext<GymAuthValue | null>(null)

function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message
  return 'Something went wrong. Please try again.'
}

export function GymAuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [owner, setOwner] = useState<OwnerProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [authError, setAuthError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const refreshOwner = useCallback(async () => {
    try {
      if (!firebaseAuth?.currentUser) throw new Error('Sign in before refreshing the owner session.')
      await firebaseAuth.currentUser.reload()
      const currentUser = firebaseAuth.currentUser
      if (!currentUser) throw new Error('Your Firebase session has ended. Sign in again.')
      setUser(currentUser)
      if (!currentUser.emailVerified) {
        setOwner(null)
        throw new Error('Your email is not verified yet. Open the verification link, then try again.')
      }
      await currentUser.getIdToken(true)
      const profile = await apiRequest<OwnerProfile>('/auth/bootstrap', {
        method: 'POST',
        body: JSON.stringify({ full_name: currentUser.displayName || null }),
      })
      setOwner(profile)
      setAuthError(null)
    } catch (error) {
      setAuthError(errorMessage(error))
    }
  }, [])

  useEffect(() => {
    if (!firebaseAuth) {
      setLoading(false)
      setAuthError(`Firebase web configuration is incomplete. Add: ${missingFirebaseConfig.join(', ')}.`)
      return
    }

    // Capture the narrowed, non-null Auth instance for the async callback.
    // TypeScript cannot preserve the module-level nullable narrowing inside it.
    const auth = firebaseAuth
    const unsubscribe = onAuthStateChanged(auth, async (nextUser) => {
      setUser(nextUser)
      setOwner(null)
      setAuthError(null)
      if (!nextUser) {
        setLoading(false)
        return
      }

      setLoading(true)
      try {
        await nextUser.reload()
        const currentUser = auth.currentUser ?? nextUser
        setUser(currentUser)
        if (!currentUser.emailVerified) {
          setAuthError('Verify your email address using the link sent by Firebase before opening the gym dashboard.')
          return
        }
        await currentUser.getIdToken(true)
        const profile = await apiRequest<OwnerProfile>('/auth/bootstrap', {
          method: 'POST',
          body: JSON.stringify({ full_name: currentUser.displayName || null }),
        })
        setOwner(profile)
      } catch (error) {
        setAuthError(errorMessage(error))
      } finally {
        setLoading(false)
      }
    })
    return unsubscribe
  }, [])

  const runAuthAction = useCallback(async (action: () => Promise<void>) => {
    setActionError(null)
    setNotice(null)
    try {
      await action()
    } catch (error) {
      setActionError(errorMessage(error))
    }
  }, [])

  const signInEmail = useCallback((email: string, password: string) => runAuthAction(async () => {
    if (!firebaseAuth) throw new Error('Firebase web configuration is incomplete.')
    await signInWithEmailAndPassword(firebaseAuth, email.trim(), password)
  }), [runAuthAction])

  const signUpEmail = useCallback((fullName: string, email: string, password: string) => runAuthAction(async () => {
    if (!firebaseAuth) throw new Error('Firebase web configuration is incomplete.')
    const credential = await createUserWithEmailAndPassword(firebaseAuth, email.trim(), password)
    await updateProfile(credential.user, { displayName: fullName.trim() })
    await sendEmailVerification(credential.user)
    await firebaseSignOut(firebaseAuth)
    setNotice('Account created. Verify your email using the link Firebase sent, then sign in.')
  }), [runAuthAction])

  const signInGoogle = useCallback(() => runAuthAction(async () => {
    if (!firebaseAuth) throw new Error('Firebase web configuration is incomplete.')
    const provider = new GoogleAuthProvider()
    // Ask Google to show the account chooser instead of silently reusing
    // the account most recently selected in this browser.
    provider.setCustomParameters({ prompt: 'select_account' })
    await signInWithPopup(firebaseAuth, provider)
  }), [runAuthAction])

  const signOut = useCallback(async () => {
    if (firebaseAuth) await firebaseSignOut(firebaseAuth)
    setOwner(null)
    setAuthError(null)
    setActionError(null)
    setNotice(null)
  }, [])

  const resendVerification = useCallback(() => runAuthAction(async () => {
    if (!firebaseAuth?.currentUser) throw new Error('Sign in first to resend verification.')
    await sendEmailVerification(firebaseAuth.currentUser)
    setNotice('A new verification email has been sent.')
  }), [runAuthAction])

  const sendPasswordReset = useCallback((email: string) => runAuthAction(async () => {
    if (!firebaseAuth) throw new Error('Firebase web configuration is incomplete.')
    await sendPasswordResetEmail(firebaseAuth, email.trim())
    setNotice('Password reset instructions have been sent if the account exists.')
  }), [runAuthAction])

  const value = useMemo(() => ({
    user, owner, loading, authError, actionError, notice,
    signInEmail, signUpEmail, signInGoogle, signOut,
    resendVerification, refreshOwner, sendPasswordReset,
  }), [user, owner, loading, authError, actionError, notice, signInEmail, signUpEmail, signInGoogle, signOut, resendVerification, refreshOwner, sendPasswordReset])

  return <GymAuthContext.Provider value={value}>{children}</GymAuthContext.Provider>
}

export function useGymAuth() {
  const value = useContext(GymAuthContext)
  if (!value) throw new Error('useGymAuth must be used within GymAuthProvider')
  return value
}

function LoginPanel() {
  const {
    user, authError, actionError, notice, signInEmail, signUpEmail, signInGoogle,
    signOut, resendVerification, refreshOwner, sendPasswordReset,
  } = useGymAuth()
  const [mode, setMode] = useState<'signin' | 'signup'>('signin')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    try {
      if (mode === 'signup') await signUpEmail(fullName, email, password)
      else await signInEmail(email, password)
    } finally {
      setBusy(false)
    }
  }

  async function withBusy(action: () => Promise<void>) {
    setBusy(true)
    try { await action() } catch { /* The auth context displays the failure. */ } finally { setBusy(false) }
  }

  if (user) {
    return (
      <main className="flex min-h-svh items-center justify-center bg-slate-950 px-4 py-10 text-slate-100">
        <section className="w-full max-w-md rounded-2xl border border-white/10 bg-slate-900 p-7 shadow-2xl">
          <div className="mb-5 flex size-12 items-center justify-center rounded-xl bg-emerald-400/10 text-emerald-300"><ShieldCheck className="size-6" /></div>
          <h1 className="text-xl font-semibold">Finish account verification</h1>
          <p className="mt-2 text-sm leading-6 text-slate-400">Signed in as {user.email}. The gym dashboard opens after Firebase verifies this email and the backend accepts the owner account.</p>
          <p className="mt-4 text-sm text-rose-300">{actionError || authError}</p>
          {notice && <p className="mt-3 text-sm text-emerald-300">{notice}</p>}
          <div className="mt-6 flex flex-col gap-2">
            {!user.emailVerified && <button className="rounded-lg border border-white/15 px-4 py-2.5 text-sm hover:bg-white/5" onClick={() => void withBusy(resendVerification)} disabled={busy}>Resend verification email</button>}
            <button className="flex items-center justify-center gap-2 rounded-lg bg-emerald-400 px-4 py-2.5 text-sm font-semibold text-slate-950 disabled:opacity-60" onClick={() => void withBusy(refreshOwner)} disabled={busy}><ArrowRight className="size-4" /> I've verified — continue</button>
            <button className="rounded-lg px-4 py-2.5 text-sm text-slate-400 hover:bg-white/5" onClick={() => void signOut()}>Sign out</button>
          </div>
        </section>
      </main>
    )
  }

  return (
    <main className="flex min-h-svh items-center justify-center bg-slate-950 px-4 py-10 text-slate-100">
      <section className="w-full max-w-md rounded-2xl border border-white/10 bg-slate-900 p-7 shadow-2xl sm:p-8">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex size-12 items-center justify-center rounded-xl bg-emerald-400/10 text-emerald-300"><Dumbbell className="size-6" /></div>
          <div><p className="text-xs font-semibold uppercase tracking-[0.2em] text-emerald-300">DFitness</p><p className="text-sm text-slate-400">Gym management workspace</p></div>
        </div>
        <h1 className="text-2xl font-semibold tracking-tight">{mode === 'signin' ? 'Welcome back' : 'Create owner account'}</h1>
        <p className="mt-2 text-sm leading-6 text-slate-400">{mode === 'signin' ? 'Sign in to securely manage your gym.' : 'Create your Firebase account. Only the allowlisted email can claim this gym.'}</p>

        <form className="mt-6 space-y-4" onSubmit={(event) => void submit(event)}>
          {mode === 'signup' && <label className="block text-sm"><span className="mb-1.5 block text-slate-300">Full name</span><input required minLength={2} maxLength={200} value={fullName} onChange={(event) => setFullName(event.target.value)} autoComplete="name" className="w-full rounded-lg border border-white/10 bg-slate-950 px-3 py-2.5 outline-none transition focus:border-emerald-400" placeholder="Your name" /></label>}
          <label className="block text-sm"><span className="mb-1.5 block text-slate-300">Email address</span><span className="relative block"><Mail className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-500" /><input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" className="w-full rounded-lg border border-white/10 bg-slate-950 py-2.5 pl-10 pr-3 outline-none transition focus:border-emerald-400" placeholder="you@example.com" /></span></label>
          <label className="block text-sm"><span className="mb-1.5 block text-slate-300">Password</span><span className="relative block"><KeyRound className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-500" /><input type="password" required minLength={6} value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={mode === 'signin' ? 'current-password' : 'new-password'} className="w-full rounded-lg border border-white/10 bg-slate-950 py-2.5 pl-10 pr-3 outline-none transition focus:border-emerald-400" placeholder="At least 6 characters" /></span></label>
          {actionError && <p role="alert" className="text-sm text-rose-300">{actionError}</p>}
          {notice && <p role="status" className="text-sm text-emerald-300">{notice}</p>}
          <button disabled={busy} type="submit" className="flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-400 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-emerald-300 disabled:cursor-not-allowed disabled:opacity-60">{busy ? <LoaderCircle className="size-4 animate-spin" /> : mode === 'signin' ? <LogIn className="size-4" /> : <UserRoundPlus className="size-4" />}{mode === 'signin' ? 'Sign in' : 'Create account'}</button>
        </form>

        {mode === 'signin' && <button className="mt-3 w-full text-center text-xs text-slate-400 hover:text-emerald-300" onClick={() => void withBusy(() => sendPasswordReset(email))} disabled={!email.trim() || busy}>Forgot password?</button>}
        <div className="my-5 flex items-center gap-3 text-[11px] uppercase tracking-widest text-slate-500"><span className="h-px flex-1 bg-white/10" />or<span className="h-px flex-1 bg-white/10" /></div>
        <button onClick={() => void withBusy(signInGoogle)} disabled={busy} className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/15 px-4 py-2.5 text-sm text-slate-200 transition hover:bg-white/5 disabled:opacity-60"><span className="font-semibold">G</span> Continue with Google</button>
        <p className="mt-6 text-center text-sm text-slate-400">{mode === 'signin' ? 'Need to create the first account?' : 'Already registered?'} <button className="font-medium text-emerald-300 hover:text-emerald-200" onClick={() => setMode(mode === 'signin' ? 'signup' : 'signin')}>{mode === 'signin' ? 'Create account' : 'Sign in'}</button></p>
      </section>
    </main>
  )
}

export function GymAuthGate({ children }: { children: ReactNode }) {
  const { user, owner, loading } = useGymAuth()

  if (loading) {
    return <div className="flex min-h-svh items-center justify-center bg-slate-950 text-emerald-300"><LoaderCircle className="size-7 animate-spin" /><span className="ml-3 text-sm text-slate-300">Checking secure session…</span></div>
  }
  if (!firebaseAuth) {
    return <main className="flex min-h-svh items-center justify-center bg-slate-950 px-4 text-slate-100"><section className="max-w-lg rounded-xl border border-white/10 bg-slate-900 p-7"><h1 className="text-lg font-semibold">Firebase setup required</h1><p className="mt-2 text-sm leading-6 text-slate-400">Add the following variables to frontend-dfitness/.env.local: {missingFirebaseConfig.join(', ')}. Restart the Vite server after updating the file.</p></section></main>
  }
  if (!user || !owner) return <LoginPanel />
  return <>{children}</>
}

export function AuthenticatedGymApp({ children }: { children: ReactNode }) {
  return <GymAuthProvider><GymAuthGate>{children}</GymAuthGate></GymAuthProvider>
}

export function GymOwnerSignOutButton() {
  const { owner, signOut } = useGymAuth()
  return <button type="button" onClick={() => void signOut()} title="Sign out" className="inline-flex h-9 items-center gap-2 rounded-lg border border-border px-3 text-xs font-medium text-muted-foreground transition hover:bg-accent hover:text-foreground"><LogOut className="size-4" /><span className="hidden max-w-32 truncate md:inline">{owner?.full_name || 'Sign out'}</span></button>
}
