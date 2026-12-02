import { useAppContext } from '../../context/AppContext'
import { PredictionLabel } from './PredictionLabel'
import { ConfidenceBar } from './ConfidenceBar'
import { GradCamOverlay } from './GradCamOverlay'
import { ModelMetadata } from './ModelMetadata'
import { ClinicalDisclaimer } from './ClinicalDisclaimer'
import { LoadingSpinner } from '../shared/LoadingSpinner'
import { ErrorBanner } from '../shared/ErrorBanner'

const panelStyle = {
  backgroundColor: 'var(--color-panel)',
  border: '1px solid var(--color-border)',
  borderRadius: 'var(--radius)',
  padding: 'var(--spacing-lg)',
  minHeight: '400px',
}

const titleStyle = { fontSize: '16px', fontWeight: 600, marginBottom: 'var(--spacing-md)' }

export function DiagnosticReport() {
  const {
    selectedImage,
    classifyResult,
    isClassifying,
    classifyError,
  } = useAppContext()

  // --- Loading state ---
  if (isClassifying) {
    return (
      <section aria-label="Diagnostic Report" style={panelStyle}>
        <h2 style={titleStyle}>Diagnostic Report</h2>
        <LoadingSpinner text="Analyzing image…" />
        <ClinicalDisclaimer />
      </section>
    )
  }

  // --- Error state ---
  if (classifyError) {
    return (
      <section aria-label="Diagnostic Report" style={panelStyle}>
        <h2 style={titleStyle}>Diagnostic Report</h2>
        <ErrorBanner message={classifyError} />
        <ClinicalDisclaimer />
      </section>
    )
  }

  // --- Gallery result ---
  if (classifyResult && selectedImage) {
    return (
      <section aria-label="Diagnostic Report" style={panelStyle}>
        <h2 style={titleStyle}>Diagnostic Report</h2>
        <PredictionLabel label={classifyResult.label} />
        <ConfidenceBar confidence={classifyResult.confidence} />
        {classifyResult.heatmap_b64 && (
          <GradCamOverlay
            originalSrc={selectedImage.url}
            heatmapB64={classifyResult.heatmap_b64}
          />
        )}
        <ModelMetadata metadata={classifyResult.model_metadata} />
        <ClinicalDisclaimer />
      </section>
    )
  }

  // --- Empty / no selection ---
  return (
    <section aria-label="Diagnostic Report" style={panelStyle}>
      <h2 style={titleStyle}>Diagnostic Report</h2>
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          height: '300px',
          color: 'var(--color-text-muted)',
          textAlign: 'center',
        }}
      >
        <p style={{ fontSize: '15px' }}>
          Select an image from the gallery to begin classification
        </p>
      </div>
      <ClinicalDisclaimer />
    </section>
  )
}
