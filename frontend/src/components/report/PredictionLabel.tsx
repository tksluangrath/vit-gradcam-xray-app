interface PredictionLabelProps {
  label: string
}

export function PredictionLabel({ label }: PredictionLabelProps) {
  const color = label === 'PNEUMONIA' ? 'var(--color-danger)' : 'var(--color-success)'

  return (
    <div style={{ marginBottom: 'var(--spacing-md)' }}>
      <p style={{ fontSize: '13px', color: 'var(--color-text-muted)', fontWeight: 500 }}>
        Prediction
      </p>
      <p style={{ fontSize: '24px', fontWeight: 700, color }}>{label}</p>
    </div>
  )
}
