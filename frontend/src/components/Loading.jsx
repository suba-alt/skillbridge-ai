export function Loading({ label = 'Loading...' }) {
  return <div className="loading-state"><span className="spinner" /><span>{label}</span></div>
}

export function ErrorState({ message, onRetry }) {
  return <div className="error-state"><strong>We hit a snag</strong><p>{message}</p>{onRetry && <button className="button secondary" onClick={onRetry}>Try again</button>}</div>
}
