import { useEffect, useState } from 'react'

export function useEngineering<T>(name: string) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    setData(null)
    setError('')

    fetch(
      import.meta.env.BASE_URL +
      'data/engineering/' + name + '.json',
      { signal: controller.signal },
    )
      .then(response => {
        if (!response.ok) {
          throw new Error('Engineering evidence unavailable')
        }

        return response.json() as Promise<T>
      })
      .then(setData)
      .catch(error => {
        if (!controller.signal.aborted) {
          setError(String(error.message ?? error))
        }
      })

    return () => controller.abort()
  }, [name])

  return {
    data,
    error,
    loading: !data && !error,
  }
}
