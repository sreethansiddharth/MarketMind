import { createContext, useContext, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import type { GlossaryTerm } from '../api/types'
import { Tooltip } from './Tooltip'

export const GlossaryContext = createContext<Record<string, GlossaryTerm>>({})

export function useGlossary() {
  return useContext(GlossaryContext)
}

interface TermProps {
  k: string
  children?: ReactNode
}

/** Jargon wrapper: shows the plain-language definition and links to the glossary. */
export function Term({ k, children }: TermProps) {
  const term = useGlossary()[k]
  if (!term) return <>{children ?? k}</>
  return (
    <Tooltip
      content={
        <>
          <strong className="block">{term.title}</strong>
          <span className="block">{term.plain_explanation}</span>
          <Link to={`/learn#${term.key}`} className="mt-1 inline-block">
            Open in glossary
          </Link>
        </>
      }
    >
      {children ?? term.title}
    </Tooltip>
  )
}
