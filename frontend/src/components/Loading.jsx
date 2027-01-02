export function Loading({ label = 'Loading...' }) {
  return <div className="loading-state" role="status" aria-live="polite"><span className="loading-orbit"><span /></span><strong>{label}</strong><p>Gathering your latest career data.</p></div>
}

export function ErrorState({ message, onRetry }) {
  return <div className="error-state" role="alert"><div className="error-symbol">!</div><strong>We hit a snag</strong><p>{message}</p>{onRetry && <button className="button secondary" onClick={onRetry}>Try again</button>}</div>
}
