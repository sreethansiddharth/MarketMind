import { formatDateIST } from '../lib/format'

interface SourceLinkProps {
  url: string
  publisher: string
  publishedAt?: string
  children?: string
}

/** Every news-derived statement links to its source with the publisher and timestamp. */
export function SourceLink({ url, publisher, publishedAt, children }: SourceLinkProps) {
  return (
    <span className="text-sm">
      <a href={url} target="_blank" rel="noopener noreferrer">
        {children ?? 'Read the source article'}
      </a>
      <span className="text-slate-600 dark:text-slate-400">
        {' '}
        · {publisher}
        {publishedAt ? ` · ${formatDateIST(publishedAt)}` : ''}
      </span>
    </span>
  )
}
