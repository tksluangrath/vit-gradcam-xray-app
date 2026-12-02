import axios from 'axios'
import { ClassifyResponse, DatasetInfoResponse, GalleryResponse } from '../types/api'

const axiosInstance = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export async function classifyImage(imageUrl: string, signal?: AbortSignal): Promise<ClassifyResponse> {
  const response = await fetch(imageUrl, { signal })
  if (!response.ok) {
    throw new Error(`Failed to fetch image: ${response.statusText}`)
  }
  const blob = await response.blob()

  const form = new FormData()
  form.append('file', blob, 'image.jpg')

  // Axios auto-sets Content-Type: multipart/form-data with the correct boundary when given FormData
  const { data } = await axiosInstance.post<ClassifyResponse>('/classify', form, { signal })
  return data
}

export async function fetchGallery(): Promise<GalleryResponse> {
  const { data } = await axiosInstance.get<GalleryResponse>('/images')
  return data
}

export async function fetchDatasetInfo(): Promise<DatasetInfoResponse> {
  const { data } = await axiosInstance.get<DatasetInfoResponse>('/dataset-info')
  return data
}
