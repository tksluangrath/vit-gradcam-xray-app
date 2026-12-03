import { createContext, useContext, useState, ReactNode } from 'react'
import { ClassifyResponse, GalleryImage } from '../types/api'

interface AppContextValue {
  selectedImage: GalleryImage | null
  setSelectedImage: (img: GalleryImage | null) => void
  classifyResult: ClassifyResponse | null
  setClassifyResult: (result: ClassifyResponse | null) => void
  isClassifying: boolean
  setIsClassifying: (loading: boolean) => void
  classifyError: string | null
  setClassifyError: (err: string | null) => void
}

const AppContext = createContext<AppContextValue | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [selectedImage, setSelectedImage] = useState<GalleryImage | null>(null)
  const [classifyResult, setClassifyResult] = useState<ClassifyResponse | null>(null)
  const [isClassifying, setIsClassifying] = useState(false)
  const [classifyError, setClassifyError] = useState<string | null>(null)

  return (
    <AppContext.Provider
      value={{
        selectedImage,
        setSelectedImage,
        classifyResult,
        setClassifyResult,
        isClassifying,
        setIsClassifying,
        classifyError,
        setClassifyError,
      }}
    >
      {children}
    </AppContext.Provider>
  )
}

export function useAppContext(): AppContextValue {
  const ctx = useContext(AppContext)
  if (!ctx) {
    throw new Error('useAppContext must be used within an AppProvider')
  }
  return ctx
}
