import { ReactNode } from 'react'

interface TwoColumnLayoutProps {
  left: ReactNode
  right: ReactNode
}

export function TwoColumnLayout({ left, right }: TwoColumnLayoutProps) {
  return (
    <>
      <style>{`
        .two-col-layout {
          display: grid;
          grid-template-columns: 2fr 3fr;
          gap: var(--spacing-lg);
          padding: var(--spacing-lg);
        }
        @media (max-width: 768px) {
          .two-col-layout {
            grid-template-columns: 1fr;
          }
        }
      `}</style>
      <div className="two-col-layout">
        <div>{left}</div>
        <div>{right}</div>
      </div>
    </>
  )
}
