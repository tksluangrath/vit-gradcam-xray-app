export function Header() {
  return (
    <header
      style={{
        backgroundColor: 'var(--color-bg)',
        borderBottom: '1px solid var(--color-border)',
        padding: 'var(--spacing-md) var(--spacing-lg)',
      }}
    >
      <h1 style={{ fontSize: '20px', fontWeight: 700 }}>Chest X-Ray Classifier</h1>
      <p style={{ fontSize: '13px', color: 'var(--color-text-muted)', marginTop: '2px' }}>
        Pneumonia detection with a Vision Transformer
      </p>
    </header>
  )
}
