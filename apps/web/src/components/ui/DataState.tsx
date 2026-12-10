import { LoaderCircle, CircleAlert } from 'lucide-react'

interface Props {
  loading: boolean
  error: string
}

export default function DataState({
  loading,
  error,
}: Props) {
  if (error) {
    return (
      <div className="workspace-data-state" role="alert">
        <CircleAlert size={18} />
        <span>{error}</span>
      </div>
    )
  }

  if (loading) {
    return (
      <div
        className="workspace-data-state"
        role="status"
      >
        <LoaderCircle
          size={18}
          className="workspace-spinner"
        />
        Loading analytical data...
      </div>
    )
  }

  return null
}
