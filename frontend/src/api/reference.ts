import { api } from './client'

export interface Limits {
  low?: number
  high?: number
  low_to?: number
  high_from?: number
}

export interface RangeRow {
  test: string
  name: string
  units: string[]
  /** what one of the unit is in the first unit */
  factors: Record<string, number>
  qualitative: string[] | null
  vital: boolean
  range: Limits | null
  source: string | null
}

export interface Age {
  age_months?: number | null
  age_days?: number | null
  sex?: 'M' | 'F' | 'Other' | null
}

export interface Extracted {
  results: { test: string; value: number | string; unit?: string }[]
  /** tests seen on the report that could not be used */
  unread: string[]
}

export const referenceApi = {
  ranges: (age: Age) =>
    api.get<{ tests: RangeRow[] }>('/reference-ranges', { params: age }).then((r) => r.data.tests),
  /** whether the server reads report photos (off unless switched on) */
  photo: () => api.get<{ photo: boolean }>('/reference-ranges').then((r) => !!r.data.photo),
  extract: (file: string) => api.post<Extracted>('/lab-reports/extract', { file }).then((r) => r.data),
}
