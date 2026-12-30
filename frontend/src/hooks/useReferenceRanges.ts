import { useQuery } from '@tanstack/react-query'
import { referenceApi, type Age } from '@/api/reference'

export function useReferenceRanges(age: Age) {
  return useQuery({
    queryKey: ['reference-ranges', age.age_months ?? null, age.age_days ?? null, age.sex ?? null],
    queryFn: () => referenceApi.ranges(age),
    staleTime: Infinity, // the ranges change with a release, not with time
  })
}
