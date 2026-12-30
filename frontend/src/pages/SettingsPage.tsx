import { useNavigate } from 'react-router-dom'
import { LogOut, User, Building2 } from 'lucide-react'
import { useAuthStore } from '@/stores/authStore'
import { clearTimes, timesCsv } from '@/lib/entryTimer'

export default function SettingsPage() {
  const { fullName, hospital, clear } = useAuthStore()
  const navigate = useNavigate()

  function download() {
    const url = URL.createObjectURL(new Blob([timesCsv()], { type: 'text/csv' }))
    const link = document.createElement('a')
    link.href = url
    link.download = 'entry-times.csv'
    link.click()
    URL.revokeObjectURL(url)
  }

  function logout() {
    clear()
    navigate('/')
  }

  return (
    <div className="max-w-md mx-auto px-4 py-6">
      <h1 className="text-xl font-semibold text-slate-800 mb-6">Settings</h1>

      {/* Profile card */}
      <div className="bg-white rounded-2xl border border-slate-100 p-5 mb-4">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-400 mb-4">Profile</h2>
        <div className="space-y-3">
          <div className="flex items-center gap-3">
            <User className="w-4 h-4 text-slate-400 flex-shrink-0" />
            <div>
              <p className="text-xs text-slate-400">Name</p>
              <p className="text-sm font-medium text-slate-700">{fullName ?? '—'}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Building2 className="w-4 h-4 text-slate-400 flex-shrink-0" />
            <div>
              <p className="text-xs text-slate-400">Hospital</p>
              <p className="text-sm font-medium text-slate-700">{hospital ?? '—'}</p>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-100 p-5 mb-4">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-400 mb-2">Entry times</h2>
        <p className="text-sm text-slate-500 mb-3">
          Time spent typing each case on this device: a case id and seconds, nothing about the patient.
        </p>
        <div className="flex gap-2">
          <button type="button" onClick={download}
            className="min-h-11 flex-1 rounded-xl border border-slate-300 text-sm font-medium text-slate-700">
            Export CSV
          </button>
          <button type="button" onClick={() => window.confirm('Delete all recorded entry times?') && clearTimes()}
            className="min-h-11 rounded-xl border border-slate-300 px-4 text-sm text-slate-600">
            Clear
          </button>
        </div>
      </div>

      <button
        onClick={logout}
        className="w-full flex items-center justify-center gap-2 bg-white border border-red-200 text-red-600 hover:bg-red-50 font-medium text-sm px-4 py-3 rounded-xl transition-colors"
      >
        <LogOut className="w-4 h-4" />
        Sign out
      </button>

      <p className="text-center text-xs text-slate-400 mt-8">
        Decision support only. The final judgement is yours.
      </p>
    </div>
  )
}
