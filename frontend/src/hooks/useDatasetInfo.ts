import { fetchDatasetInfo } from '../api/client'
import { DatasetInfoResponse } from '../types/api'
import { useFetch } from './useFetch'

interface UseDatasetInfoResult {
  datasetInfo: DatasetInfoResponse | null
  loading: boolean
  error: string | null
}

export function useDatasetInfo(): UseDatasetInfoResult {
  const { data: datasetInfo, loading, error } = useFetch(
    fetchDatasetInfo,
    'Failed to load dataset info',
  )
  return { datasetInfo, loading, error }
}
