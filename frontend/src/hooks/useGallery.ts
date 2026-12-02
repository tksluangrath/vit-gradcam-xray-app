import { fetchGallery } from '../api/client'
import { GalleryImage } from '../types/api'
import { useFetch } from './useFetch'

interface UseGalleryResult {
  images: GalleryImage[]
  loading: boolean
  error: string | null
}

export function useGallery(): UseGalleryResult {
  const { data, loading, error } = useFetch(fetchGallery, 'Failed to load gallery')
  return { images: data?.images ?? [], loading, error }
}
