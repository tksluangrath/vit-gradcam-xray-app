import { useFetch } from '../../hooks/useFetch'
import { fetchGallery } from '../../api/client'
import { useClassify } from '../../hooks/useClassify'
import { useAppContext } from '../../context/AppContext'
import { GalleryImage } from '../../types/api'
import { GalleryGrid } from './GalleryGrid'
import { GalleryLoader } from './GalleryLoader'
import { ErrorBanner } from '../shared/ErrorBanner'

export function ImageGallery() {
  const { data, loading, error } = useFetch(fetchGallery, 'Failed to load gallery')
  const images = data?.images ?? []
  const { classify } = useClassify()
  const { selectedImage, setSelectedImage } = useAppContext()

  const handleSelect = (img: GalleryImage) => {
    setSelectedImage(img)
    void classify(img)
  }

  return (
    <section aria-label="Image Gallery">
      <h2 className="gallery-heading">
        Image Gallery
        {!loading && !error && (
          <span className="gallery-heading__count">({images.length} images)</span>
        )}
      </h2>

      {loading && <GalleryLoader />}
      {error && <ErrorBanner message={error} />}
      {!loading && !error && (
        <GalleryGrid
          images={images}
          selectedId={selectedImage?.id ?? null}
          onSelect={handleSelect}
        />
      )}
    </section>
  )
}
