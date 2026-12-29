import { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  ArrowRight,
  CalendarClock,
  CreditCard,
  IdCard,
  IndianRupee,
  RefreshCw,
  UserRoundPlus,
  Users,
  Wallet,
  type LucideIcon,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Button } from '@/components/ui/button'
import { useDashboardNavigation } from '@/components/watermelon/capitalio-dashboard/components/capitalio/navigation'
import { fetchOverview, type OverviewData } from './overview-api'

function formatINR(value: number) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(value)
}

function formatINRFromPaise(value: number) {
  return formatINR(value / 100)
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    timeZone: 'Asia/Kolkata',
  }).format(new Date(`${value}T12:00:00+05:30`))
}

function formatDateTime(value: string) {
  return new Intl.DateTimeFormat('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    timeZone: 'Asia/Kolkata',
  }).format(new Date(value))
}

function getInitials(name: string) {
  const words = name.trim().split(/\s+/).filter(Boolean)
  if (words.length === 0) return '?'
  return words.length === 1
    ? words[0].slice(0, 2).toUpperCase()
    : `${words[0][0]}${words[words.length - 1][0]}`.toUpperCase()
}

const goalLabels: Record<string, string> = {
  weight_loss: 'Weight loss',
  weight_gain: 'Weight gain',
  fitness: 'Fitness',
  bodybuilding: 'Bodybuilding',
  aerobics: 'Aerobics',
  health: 'General health',
}

function getGoalText(goals: string[]) {
  if (goals.length === 0) return 'Goal not set'
  return goals.map((goal) => goalLabels[goal] ?? goal.replaceAll('_', ' ')).join(', ')
}

function MetricCard({ metric }: {
  metric: {
    label: string
    value: string
    note: string
    icon: LucideIcon
    iconClass: string
  }
}) {
  const Icon = metric.icon

  return (
    <article className="rounded-2xl border border-border bg-card p-5 shadow-[0_1px_2px_rgb(24_34_25/3%)]">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium text-muted-foreground">{metric.label}</p>
          <p className="mt-3 truncate text-[clamp(1.45rem,2.2vw,1.9rem)] font-semibold tracking-tight text-foreground">
            {metric.value}
          </p>
        </div>
        <div className={`flex size-10 shrink-0 items-center justify-center rounded-xl ${metric.iconClass}`}>
          <Icon className="size-[19px]" strokeWidth={1.9} />
        </div>
      </div>
      <p className="mt-3 text-xs text-muted-foreground">{metric.note}</p>
    </article>
  )
}

function PanelHeading({
  title,
  subtitle,
  action,
}: {
  title: string
  subtitle?: string
  action?: React.ReactNode
}) {
  return (
    <div className="flex items-start justify-between gap-3">
      <div>
        <h2 className="text-sm font-semibold tracking-tight text-foreground">{title}</h2>
        {subtitle ? <p className="mt-1 text-xs text-muted-foreground">{subtitle}</p> : null}
      </div>
      {action}
    </div>
  )
}

function EmptyMessage({ children }: { children: React.ReactNode }) {
  return <p className="py-6 text-center text-xs text-muted-foreground">{children}</p>
}

export function OverviewPage() {
  const { navigate } = useDashboardNavigation()
  const [overview, setOverview] = useState<OverviewData | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)

  const loadOverview = useCallback(async () => {
    setLoading(true)
    setLoadError(null)
    try {
      const result = await fetchOverview()
      setOverview(result)
    } catch (cause) {
      setLoadError(cause instanceof Error ? cause.message : 'Unable to load the gym overview.')
      setOverview(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadOverview()
  }, [loadOverview])

  const formattedDate = new Intl.DateTimeFormat('en-IN', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: 'Asia/Kolkata',
  }).format(new Date())

  const metrics = [
    {
      label: 'Total members',
      value: overview ? overview.totalMembers.toLocaleString('en-IN') : '—',
      note: 'Non-archived member profiles',
      icon: Users,
      iconClass: 'bg-[#edf5e2] text-[#648d35]',
    },
    {
      label: 'Active memberships',
      value: overview ? overview.activeMemberships.toLocaleString('en-IN') : '—',
      note: 'Paid and within membership dates',
      icon: IdCard,
      iconClass: 'bg-[#e9f1fa] text-[#5279a8]',
    },
    {
      label: 'Monthly collections',
      value: overview ? formatINRFromPaise(overview.monthlyCollectionsPaise) : '—',
      note: 'Successful payments this month',
      icon: Wallet,
      iconClass: 'bg-[#e8f4ed] text-[#438866]',
    },
    {
      label: 'Expiring in 7 days',
      value: overview ? overview.expiringIn7Days.toLocaleString('en-IN') : '—',
      note: 'Paid memberships nearing expiry',
      icon: CalendarClock,
      iconClass: 'bg-[#fbf1e3] text-[#b17b34]',
    },
  ]

  const revenueData = (overview?.revenueBuckets ?? []).map((bucket) => ({
    month: bucket.label,
    revenue: bucket.revenuePaise / 100,
  }))
  const health = overview?.membershipHealth
  const totalMemberships = health?.total ?? 0
  const healthRows = [
    { label: 'Active', count: health?.active ?? 0, className: 'bg-[#8fbd4b]' },
    { label: 'Pending payment', count: health?.pendingPayment ?? 0, className: 'bg-[#e2a34f]' },
    { label: 'Other statuses', count: health?.other ?? 0, className: 'bg-[#6388ba]' },
  ].map((item) => ({
    ...item,
    percent: totalMemberships > 0 ? (item.count / totalMemberships) * 100 : 0,
  }))

  return (
    <section className="mx-auto flex w-full max-w-[1600px] flex-col gap-6 p-4 pb-10 md:p-7 xl:p-8">
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
        <div>
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <span className="rounded-full border border-[#dce9cb] bg-[#f0f7e7] px-2.5 py-1 text-[10px] font-semibold tracking-[0.13em] text-[#658b38]">
              GYM OVERVIEW
            </span>
            <span className="text-xs text-muted-foreground">
              {loading ? 'Loading database data…' : loadError ? 'Data unavailable' : 'Live database data'}
            </span>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground md:text-[28px]">
            Welcome back, Owner
          </h1>
          <p className="mt-1.5 text-sm text-muted-foreground">
            Here&apos;s what&apos;s happening with your gym today.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="mr-1 hidden text-xs text-muted-foreground xl:inline">{formattedDate}</span>
          <Button variant="outline" size="sm" onClick={() => void loadOverview()} disabled={loading}>
            <RefreshCw className={`size-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
          <Button variant="outline" size="sm" onClick={() => navigate('/members/new')}>
            <UserRoundPlus className="size-4" />
            Add member
          </Button>
          <Button size="sm" onClick={() => navigate('/memberships/new')}>
            <IdCard className="size-4" />
            New membership
          </Button>
        </div>
      </div>

      {loadError ? (
        <div role="alert" className="flex flex-col gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="font-semibold">Unable to load live overview data</p>
            <p className="mt-1 text-xs">{loadError}</p>
          </div>
          <Button variant="outline" size="sm" onClick={() => void loadOverview()} disabled={loading}>
            Try again
          </Button>
        </div>
      ) : null}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 2xl:grid-cols-4">
        {metrics.map((metric) => <MetricCard key={metric.label} metric={metric} />)}
      </div>

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1.7fr)_minmax(290px,0.9fr)]">
        <article className="min-w-0 rounded-2xl border border-border bg-card p-5 shadow-[0_1px_2px_rgb(24_34_25/3%)] md:p-6">
          <PanelHeading
            title="Revenue overview"
            subtitle="Successful payment collections · INR"
            action={<span className="rounded-lg bg-secondary px-3 py-1.5 text-xs font-medium text-secondary-foreground">Last 6 months</span>}
          />
          <div className="mt-5 h-[260px] w-full min-w-0">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={revenueData} margin={{ top: 8, right: 8, left: -14, bottom: 0 }}>
                <defs>
                  <linearGradient id="gymRevenueFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#9bc95c" stopOpacity={0.28} />
                    <stop offset="100%" stopColor="#9bc95c" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid vertical={false} stroke="#e9eee5" strokeDasharray="3 3" />
                <XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fill: '#879184', fontSize: 12 }} dy={10} />
                <YAxis axisLine={false} tickLine={false} tick={{ fill: '#879184', fontSize: 11 }} tickFormatter={(value: number) => `₹${Math.round(value / 1000)}k`} width={48} />
                <Tooltip
                  formatter={(value) => formatINR(Number(value ?? 0))}
                  contentStyle={{ borderRadius: 12, border: '1px solid #e5eae1', boxShadow: '0 8px 24px rgb(20 30 20 / 8%)', fontSize: 12 }}
                  labelStyle={{ color: '#53604f', fontWeight: 600, marginBottom: 4 }}
                />
                <Area type="monotone" dataKey="revenue" name="Collections" stroke="#87b84a" strokeWidth={2.5} fill="url(#gymRevenueFill)" activeDot={{ r: 5, strokeWidth: 0, fill: '#79a83f' }} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          {!loading && !loadError && revenueData.every((item) => item.revenue === 0) ? (
            <p className="text-center text-xs text-muted-foreground">No successful payment collections in these six calendar months.</p>
          ) : null}
        </article>

        <article className="rounded-2xl border border-border bg-card p-5 shadow-[0_1px_2px_rgb(24_34_25/3%)] md:p-6">
          <PanelHeading title="Membership health" subtitle="Current membership status snapshot" />
          <div className="mt-6 flex items-center gap-3">
            <div className="flex size-12 items-center justify-center rounded-xl bg-[#edf5e2] text-[#648d35]">
              <Activity className="size-5" />
            </div>
            <div>
              <p className="text-2xl font-semibold tracking-tight">{overview ? overview.activeMemberships.toLocaleString('en-IN') : '—'}</p>
              <p className="text-xs text-muted-foreground">Active memberships</p>
            </div>
          </div>
          <div className="mt-6 flex h-2.5 overflow-hidden rounded-full bg-secondary">
            {healthRows.map((item) => (
              <div key={item.label} className={item.className} style={{ width: `${item.percent}%` }} />
            ))}
          </div>
          <div className="mt-5 space-y-4">
            {healthRows.map((item) => (
              <div key={item.label} className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <span className={`size-2.5 rounded-full ${item.className}`} />
                  <span className="text-sm text-muted-foreground">{item.label}</span>
                </div>
                <span className="text-sm font-semibold text-foreground">{overview ? item.count.toLocaleString('en-IN') : '—'}</span>
              </div>
            ))}
          </div>
          <p className="mt-5 border-t border-border pt-4 text-xs leading-relaxed text-muted-foreground">
            Other statuses include upcoming, expired and cancelled memberships. Expiring memberships are included in the active count.
          </p>
        </article>
      </div>

      <div className="grid min-w-0 gap-4 xl:grid-cols-2">
        <article className="min-w-0 rounded-2xl border border-border bg-card p-5 shadow-[0_1px_2px_rgb(24_34_25/3%)] md:p-6">
          <PanelHeading
            title="Upcoming expirations"
            subtitle="Paid memberships approaching their end date"
            action={
              <Button variant="ghost" size="sm" className="h-8 px-2 text-xs" onClick={() => navigate('/memberships')}>
                View all <ArrowRight className="ml-1 size-3.5" />
              </Button>
            }
          />
          <div className="mt-4 divide-y divide-border">
            {overview?.upcomingExpiries.map((member) => (
              <div key={member.id} className="flex items-center gap-3 py-3 first:pt-1 last:pb-0">
                <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-[#eff4e9] text-xs font-semibold text-[#5d7c3d]">
                  {getInitials(member.memberName)}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-foreground">{member.memberName}</p>
                  <p className="mt-0.5 text-xs text-muted-foreground">{member.planName} plan</p>
                </div>
                <div className="shrink-0 text-right">
                  <p className="text-xs font-semibold text-foreground">{formatDate(member.endDate)}</p>
                  <p className="mt-0.5 text-[11px] text-[#a47737]">{member.daysRemaining === 0 ? 'Expires today' : `${member.daysRemaining} days left`}</p>
                </div>
              </div>
            ))}
            {!loading && !loadError && overview?.upcomingExpiries.length === 0 ? (
              <EmptyMessage>No paid memberships are due to expire in the next 7 days.</EmptyMessage>
            ) : null}
            {loading ? <EmptyMessage>Loading upcoming expirations…</EmptyMessage> : null}
          </div>
        </article>

        <article className="min-w-0 rounded-2xl border border-border bg-card p-5 shadow-[0_1px_2px_rgb(24_34_25/3%)] md:p-6">
          <PanelHeading
            title="Recently joined members"
            subtitle="Latest active member registrations"
            action={
              <Button variant="ghost" size="sm" className="h-8 px-2 text-xs" onClick={() => navigate('/members')}>
                View all <ArrowRight className="ml-1 size-3.5" />
              </Button>
            }
          />
          <div className="mt-4 divide-y divide-border">
            {overview?.recentMembers.map((member) => (
              <div key={member.id} className="flex items-center gap-3 py-3 first:pt-1 last:pb-0">
                <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-[#edf1f8] text-xs font-semibold text-[#58749b]">
                  {getInitials(member.fullName)}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-foreground">{member.fullName}</p>
                  <p className="mt-0.5 text-xs text-muted-foreground">{getGoalText(member.goals)}</p>
                </div>
                <p className="shrink-0 text-xs text-muted-foreground">{formatDateTime(member.createdAt)}</p>
              </div>
            ))}
            {!loading && !loadError && overview?.recentMembers.length === 0 ? (
              <EmptyMessage>No members have been registered yet.</EmptyMessage>
            ) : null}
            {loading ? <EmptyMessage>Loading recent members…</EmptyMessage> : null}
          </div>
        </article>
      </div>

      <div className="rounded-2xl border border-[#dfe9d3] bg-[#f0f6e9] p-4 md:flex md:items-center md:justify-between md:gap-4 md:px-5">
        <div className="flex items-start gap-3">
          <div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-white text-[#648d35]">
            <IndianRupee className="size-5" />
          </div>
          <div>
            <p className="text-sm font-semibold text-[#2f4026]">Keep your gym records up to date</p>
            <p className="mt-1 text-xs leading-relaxed text-[#65765a]">Register a member, create a membership or record a payment from one place.</p>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-2 md:mt-0">
          <Button size="sm" variant="outline" className="border-[#d6e4c8] bg-white hover:bg-[#f8fbf5]" onClick={() => navigate('/payments')}>
            <CreditCard className="size-4" /> Payments
          </Button>
          <Button size="sm" onClick={() => navigate('/members/new')}>
            <UserRoundPlus className="size-4" /> Add member
          </Button>
        </div>
      </div>
    </section>
  )
}
