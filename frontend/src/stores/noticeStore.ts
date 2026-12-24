import { create } from 'zustand'

/** A message about the current session that must survive the screen changing underneath it. */
interface NoticeState {
  notice: string | null
  setNotice: (notice: string | null) => void
}

export const useNoticeStore = create<NoticeState>()((set) => ({
  notice: null,
  setNotice: (notice) => set({ notice }),
}))
