import { ArrowLeft, CircleAlert, ExternalLink, FileArchive } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { Link, NavLink, Outlet, useLocation, useMatch, useParams } from 'react-router'

import { ApiError } from '../api/client'
import { isInProgress, type RepositoryDetail } from '../api/repositories'
import CollectionPicker from '../components/library/CollectionPicker'
import LabelEditor from '../components/library/LabelEditor'
import RepositoryActions from '../components/library/RepositoryActions'
import AnalysisProgress from '../components/repository/AnalysisProgress'
import StatusBadge from '../components/repository/StatusBadge'
import { ZipPicker } from '../components/library/RepositoryActions'
import { buttonClass } from '../components/ui/button'
import { usePageTitle } from '../hooks/usePageTitle'
import { useReloadOnNewVersion, useRepository, useStartAnalysis, useUploadNewVersion } from '../hooks/useRepositories'
import type { RepositoryContext } from '../hooks/useRepositoryContext'
import { cn } from '../lib/cn'
import { formatRelativeTime } from '../lib/format'
import Skeleton from '../components/ui/Skeleton'
import Spinner from '../components/ui/Spinner'

/** Retrying means analyzing GitHub again, or for an upload, choosing the ZIP again. */
function RetryButton({ repository, label }: { repository: RepositoryDetail; label: string }) {
  const retry = useStartAnalysis(repository.id)
  const upload = useUploadNewVersion(repository.id)
  const error = retry.error ?? upload.error
  return (
    <>
      {error && <p className="mt-2 text-sm text-danger">{error.message}</p>}
      {repository.source_type === 'zip' ? (
        <div className="mt-4">
          <ZipPicker
            label="Upload the ZIP again"
            onPick={(file) => upload.mutate(file)}
            disabled={upload.isPending}
            pending={upload.isPending}
          />
        </div>
      ) : (
        <button
          type="button"
          onClick={() => retry.mutate()}
          disabled={retry.isPending}
          className={buttonClass('secondary', 'mt-4')}
        >
          {retry.isPending && <Spinner tone="current" />}
          {retry.isPending ? 'Starting…' : label}
        </button>
      )}
    </>
  )
}

/** Shown above the tabs while a refresh runs, or after one failed. The previous version stays usable. */
function RefreshBanner({ repository }: { repository: RepositoryDetail }) {
  const latest = repository.latest_analysis
  const current = repository.current_analysis
  if (!latest || !current || latest.id === current.id) return null

  if (isInProgress(latest)) {
    return (
      <section aria-label="Refresh" className="mb-6 flex flex-wrap items-center gap-3 rounded-xl border border-mark/25 bg-surface px-5 py-3.5 text-sm">
        <StatusBadge status={latest.status} />
        <p className="text-muted">
          Version {latest.version} is being analyzed. You are looking at version {current.version} until it is ready.
        </p>
      </section>
    )
  }
  return (
    <section role="alert" className="mb-6 rounded-xl border border-danger/30 bg-surface px-5 py-4 text-sm">
      <p>
        <span className="font-medium text-danger">The refresh failed.</span>{' '}
        <span className="text-muted">
          {latest.error_message ?? 'Something went wrong.'} You are looking at version {current.version}, analyzed{' '}
          {formatRelativeTime(current.completed_at ?? current.created_at)}.
        </span>
      </p>
      <RetryButton repository={repository} label="Try the refresh again" />
    </section>
  )
}

function FailedCard({ repository, message }: { repository: RepositoryDetail; message: string }) {
  return (
    <section role="alert" className="rounded-xl border border-danger/30 bg-surface p-6">
      <div className="flex gap-3">
        <CircleAlert size={20} className="mt-0.5 shrink-0 text-danger" aria-hidden="true" />
        <div>
          <h2 className="font-semibold">This repository could not be analyzed</h2>
          <p className="mt-1.5 text-muted">{message}</p>
          <RetryButton repository={repository} label="Try again" />
        </div>
      </div>
    </section>
  )
}

interface Tab {
  to: string
  label: string
  end?: boolean
  count?: number
}

function TabLink({ tab }: { tab: Tab }) {
  return (
    <NavLink
      to={tab.to}
      end={tab.end}
      className={({ isActive }) =>
        cn(
          'flex shrink-0 items-center gap-1.5 border-b-2 px-3 py-2.5 text-sm transition-colors',
          isActive ? 'border-mark text-ink' : 'border-transparent text-muted hover:text-ink',
        )
      }
    >
      {tab.label}{' '}
      {tab.count !== undefined && (
        <span className="rounded-full bg-raised px-1.5 text-xs text-muted tabular-nums">
          {tab.count.toLocaleString('en')}
        </span>
      )}
    </NavLink>
  )
}

/** Two groups: understanding the code, then preparing to talk about it. */
function Tabs({ repository }: { repository: RepositoryDetail }) {
  const base = `/repositories/${repository.id}`
  const bar = useRef<HTMLElement>(null)
  const { pathname } = useLocation()
  useEffect(() => {
    // On a phone the bar scrolls sideways: keep the open tab in sight.
    const active = bar.current?.querySelector<HTMLElement>('[aria-current="page"]')
    if (bar.current && active) bar.current.scrollLeft = active.offsetLeft - (bar.current.clientWidth - active.offsetWidth) / 2
  }, [pathname])
  const totals = repository.current_analysis?.code_stats?.totals
  const explore: Tab[] = [
    { to: base, label: 'Overview', end: true },
    { to: `${base}/files`, label: 'Files', count: repository.current_analysis?.file_count },
    { to: `${base}/dependencies`, label: 'Dependencies', count: totals?.dependencies },
    { to: `${base}/history`, label: 'History' },
  ]
  const prepare: Tab[] = [
    { to: `${base}/chat`, label: 'Chat' },
    { to: `${base}/interview`, label: 'Interview' },
    { to: `${base}/notes`, label: 'Notes' },
  ]

  return (
    <nav
      ref={bar}
      aria-label="Repository sections"
      className="sticky top-0 z-20 mb-6 flex items-center overflow-x-auto overflow-y-hidden bg-canvas shadow-[inset_0_-1px_0_var(--color-line)] [scrollbar-width:none]"
    >
      {explore.map((tab) => (
        <TabLink key={tab.label} tab={tab} />
      ))}
      <span aria-hidden="true" className="mx-2 h-4 w-px shrink-0 bg-line" />
      {prepare.map((tab) => (
        <TabLink key={tab.label} tab={tab} />
      ))}
    </nav>
  )
}

function Meta({ repository, compact }: { repository: RepositoryDetail; compact: boolean }) {
  const shown = repository.current_analysis
  const badge = shown ?? repository.latest_analysis
  const githubUrl = shown?.github_metadata?.html_url ?? repository.source_url
  return (
    <div className={cn('flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted', !compact && 'mt-3')}>
      {/* A finished analysis is the normal case, so only the others are pointed out. */}
      {badge && badge.status !== 'completed' && <StatusBadge status={badge.status} />}
      {compact ? null : repository.source_type === 'zip' ? (
        <span className="inline-flex items-center gap-1.5">
          <FileArchive size={14} aria-hidden="true" />
          Uploaded as a ZIP file
        </span>
      ) : (
        githubUrl && (
          <a href={githubUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 hover:text-ink">
            View on GitHub
            <ExternalLink size={13} aria-hidden="true" />
          </a>
        )
      )}
      {shown?.commit_sha && (
        <span>
          Commit <span className="font-mono text-[13px] text-ink/80">{shown.commit_sha.slice(0, 7)}</span>
        </span>
      )}
      {shown?.completed_at && <span>Analyzed {formatRelativeTime(shown.completed_at)}</span>}
      {shown && shown.version > 1 && <span>Version {shown.version}</span>}
    </div>
  )
}

export default function RepositoryPage() {
  const { repositoryId = '' } = useParams()
  const onOverview = useMatch('/repositories/:repositoryId') !== null
  const { data: repository, isPending, error } = useRepository(repositoryId)
  useReloadOnNewVersion(repository)
  usePageTitle(repository?.name)

  const back = (
    <Link to="/dashboard" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink">
      <ArrowLeft size={15} aria-hidden="true" />
      Dashboard
    </Link>
  )

  if (isPending) {
    return (
      <div role="status" className="mx-auto max-w-6xl">
        <span className="sr-only">Loading repository…</span>
        <Skeleton className="h-9 w-56" />
        <Skeleton className="mt-3 h-4 w-80 max-w-full" />
        <div className="mt-8 flex gap-8 border-b border-line pb-3">
          {['w-14', 'w-12', 'w-20', 'w-14'].map((width, index) => (
            <Skeleton key={index} className={`h-4 ${width}`} />
          ))}
        </div>
        <div className="mt-6 grid gap-6 xl:grid-cols-[minmax(0,1fr)_20rem]">
          <Skeleton className="h-64 rounded-xl" />
          <Skeleton className="h-64 rounded-xl" />
        </div>
      </div>
    )
  }

  if (error || !repository) {
    const notFound = error instanceof ApiError && (error.status === 404 || error.status === 422)
    return (
      <div className="mx-auto max-w-6xl">
        {back}
        <h1 className="mt-6 text-2xl font-semibold">{notFound ? 'Repository not found' : 'Something went wrong'}</h1>
        <p className="mt-2 text-muted">
          {notFound
            ? "It may have been removed, or it isn't in your library."
            : 'The repository could not be loaded. Try again in a moment.'}
        </p>
      </div>
    )
  }

  const analysis = repository.latest_analysis
  const shown = repository.current_analysis
  const description = shown?.github_metadata?.description
  // The newest finished version is shown, even while a newer one is being analyzed.
  const context: RepositoryContext | null = shown ? { repository, analysis: shown } : null
  const compact = context !== null && !onOverview

  return (
    <div className="mx-auto max-w-6xl">
      {/* The overview introduces the repository. Every other tab is for working in, so the
          header shrinks to one row there and leaves the screen to the content. */}
      <header className={cn('flex gap-4', compact ? 'mb-2 items-start justify-between sm:items-center' : 'mb-6 flex-col sm:flex-row sm:items-start sm:justify-between')}>
        <div className={cn('min-w-0 flex-1', compact && 'flex flex-wrap items-baseline gap-x-4 gap-y-1')}>
          <h1 className={cn('font-bold wrap-anywhere', compact ? 'text-xl' : 'text-3xl sm:text-4xl')}>
            {repository.owner && <span className="font-normal text-muted">{repository.owner}/</span>}
            {repository.name}
          </h1>
          {!compact && description && <p className="mt-2 max-w-2xl text-lg text-muted">{description}</p>}
          <Meta repository={repository} compact={compact} />
          {!compact && (
            <div className="mt-4 flex flex-wrap items-center gap-1.5">
              <LabelEditor repositoryId={repository.id} labels={repository.labels} />
              <CollectionPicker repositoryId={repository.id} memberOf={repository.collection_ids} />
            </div>
          )}
        </div>
        <RepositoryActions repository={repository} />
      </header>

      {context ? (
        <>
          <RefreshBanner repository={repository} />
          <Tabs repository={repository} />
          <Outlet context={context} />
        </>
      ) : !analysis ? (
        <FailedCard repository={repository} message="This repository has not been analyzed yet." />
      ) : isInProgress(analysis) ? (
        <AnalysisProgress status={analysis.status} sourceType={repository.source_type} />
      ) : (
        <FailedCard
          repository={repository}
          message={analysis.error_message ?? 'Something went wrong while analyzing this repository.'}
        />
      )}
    </div>
  )
}
