import { useFetch } from '../../hooks/useFetch'
import { fetchDatasetInfo } from '../../api/client'
import { LoadingSpinner } from '../shared/LoadingSpinner'
import { ErrorBanner } from '../shared/ErrorBanner'

export function DatasetInfoPanel() {
  const { data: datasetInfo, loading, error } = useFetch(fetchDatasetInfo, 'Failed to load dataset info')

  if (loading) return <LoadingSpinner text="Loading dataset info…" />
  if (error) return <ErrorBanner message={error} />
  if (!datasetInfo) return null

  const dist = datasetInfo.class_distribution
  const total = dist.NORMAL + dist.PNEUMONIA
  const bars = [
    { label: 'NORMAL', count: dist.NORMAL, color: 'var(--color-success)' },
    { label: 'PNEUMONIA', count: dist.PNEUMONIA, color: 'var(--color-danger)' },
  ]

  return (
    <section
      aria-label="Dataset Information"
      style={{
        backgroundColor: 'var(--color-panel)',
        borderTop: '1px solid var(--color-border)',
        padding: 'var(--spacing-lg)',
      }}
    >
      <h2 style={{ fontSize: '16px', fontWeight: 600, marginBottom: 'var(--spacing-md)' }}>
        Dataset Information
      </h2>
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: 'var(--spacing-xl)',
          alignItems: 'flex-start',
        }}
      >
        {/* Dataset name + link */}
        <div>
          <p style={{ fontSize: '13px', color: 'var(--color-text-muted)', marginBottom: '4px' }}>
            Dataset
          </p>
          <a
            href={datasetInfo.hf_url}
            target="_blank"
            rel="noopener noreferrer"
            style={{ fontSize: '14px', fontWeight: 500 }}
          >
            {datasetInfo.name} ↗
          </a>
        </div>

        {/* Split counts */}
        <div>
          <p style={{ fontSize: '13px', color: 'var(--color-text-muted)', marginBottom: '4px' }}>
            Splits
          </p>
          <p style={{ fontSize: '14px' }}>
            Train: {datasetInfo.train_count.toLocaleString()} &nbsp;·&nbsp;
            Test: {datasetInfo.test_count.toLocaleString()} &nbsp;·&nbsp;
            Val: {datasetInfo.validation_count.toLocaleString()}
          </p>
        </div>

        {/* Class distribution */}
        <div style={{ flexGrow: 1, minWidth: '200px' }}>
          <p style={{ fontSize: '13px', color: 'var(--color-text-muted)', marginBottom: '8px' }}>
            Class Distribution (Training Set)
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {bars.map(({ label, count, color }) => (
              <div key={label} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ fontSize: '12px', width: '80px', color: 'var(--color-text-muted)' }}>
                  {label}
                </span>
                <div
                  style={{
                    flex: 1,
                    height: '14px',
                    backgroundColor: 'var(--color-panel)',
                    border: '1px solid var(--color-border)',
                    borderRadius: '3px',
                    overflow: 'hidden',
                  }}
                >
                  <div
                    style={{
                      width: `${total > 0 ? (count / total) * 100 : 0}%`,
                      height: '100%',
                      backgroundColor: color,
                    }}
                  />
                </div>
                <span style={{ fontSize: '12px', width: '50px', textAlign: 'right' }}>
                  {count.toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}
