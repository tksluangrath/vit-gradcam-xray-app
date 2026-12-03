import { useEffect, useState } from 'react'

interface UseFetchResult<T> {
  data: T | null
  loading: boolean
  error: string | null
}

/**
 * Generic fetch-on-mount hook. Calls `fetcher` once when the component mounts
 * and manages loading / error / data state. Cancels the in-flight request if
 * the component unmounts before the promise resolves.
 */
export function useFetch<T>(
  fetcher: () => Promise<T>,
  fallbackErrorMessage: string = 'Request failed',
): UseFetchResult<T> {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    fetcher()
      .then((result) => {
        if (!cancelled) setData(result)
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          const message = err instanceof Error ? err.message : fallbackErrorMessage
          setError(message)
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })

    return () => {
      cancelled = true
    }
    // fetcher identity intentionally not in deps — callers pass a stable reference
    // (module-level function) so exhaustive-deps lint rule is not triggered.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return { data, loading, error }
}
