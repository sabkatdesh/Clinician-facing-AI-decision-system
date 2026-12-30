import type { IntakeFormData } from '@/types/intake'
import { useReferenceRanges } from '@/hooks/useReferenceRanges'
import { calcBMI } from '@/lib/compose'
import { intakePayload } from '@/lib/intakePayload'
import { hintFor, rangeText } from '@/lib/labPayload'

interface Props {
  form: IntakeFormData
  onChange: (patch: Partial<IntakeFormData>) => void
}

export default function Step3Vitals({ form, onChange }: Props) {
  // hints for the age typed at step 1; only where a sourced range exists
  const { age_years, age_months, age_days, sex } = intakePayload(form)
  const typed = age_years !== undefined || age_months !== undefined
  const { data: ranges } = useReferenceRanges({
    age_months: typed ? (age_years ?? 0) * 12 + (age_months ?? 0) : undefined,
    age_days,
    sex,
  })

  function hint(test: string, value: string) {
    const row = ranges?.find((r) => r.test === test)
    if (!row?.range) return null
    const flag = hintFor(row, value, row.units[0])
    return (
      <p className="mt-1 text-xs text-slate-500">
        {flag && <span className="mr-1 font-medium text-amber-800">{flag}.</span>}
        {rangeText(row)} <span className="text-slate-400">({row.source})</span>
      </p>
    )
  }

  // the range is in Celsius
  const celsius =
    form.temperatureUnit === 'F' && form.temperature
      ? String(((Number(form.temperature) - 32) * 5) / 9)
      : form.temperature

  function handleVital(field: keyof IntakeFormData, value: string) {
    const patch: Partial<IntakeFormData> = { [field]: value }
    if (field === 'weight' || field === 'height') {
      const w = field === 'weight' ? value : form.weight
      const h = field === 'height' ? value : form.height
      patch.bmi = calcBMI(w, h)
    }
    onChange(patch)
  }

  return (
    <div className="space-y-5">
      {/* Temperature */}
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1.5">Temperature</label>
        <div className="flex gap-2">
          <input
            type="number"
            inputMode="decimal"
            aria-label="Temperature"
            value={form.temperature}
            onChange={e => onChange({ temperature: e.target.value })}
            step="0.1"
            className="input-field flex-1"
          />
          <div className="flex rounded-xl border border-slate-200 overflow-hidden">
            {(['C', 'F'] as const).map(u => (
              <button
                key={u}
                type="button"
                onClick={() => onChange({ temperatureUnit: u })}
                className={`px-4 py-2.5 text-sm font-medium transition-colors ${
                  form.temperatureUnit === u
                    ? 'bg-brand-700 text-white'
                    : 'text-slate-500 hover:bg-slate-50'
                }`}
              >
                °{u}
              </button>
            ))}
          </div>
        </div>
        {hint('temperature', celsius)}
      </div>

      {/* Blood pressure */}
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1.5">
          Blood pressure <span className="text-slate-400 font-normal">mmHg</span>
        </label>
        <div className="flex items-center gap-2">
          <VitalInput
            label="Systolic blood pressure"
            value={form.bpSystolic}
            onChange={v => handleVital('bpSystolic', v)}
          />
          <span className="text-slate-400 text-lg">/</span>
          <VitalInput
            label="Diastolic blood pressure"
            value={form.bpDiastolic}
            onChange={v => handleVital('bpDiastolic', v)}
          />
        </div>
        {hint('bp_systolic', form.bpSystolic)}
      </div>

      {/* Row: HR + RR */}
      <div className="grid grid-cols-2 gap-4">
        <LabeledVital
          label="Heart rate"
          unit="/min"
          value={form.heartRate}
          onChange={v => handleVital('heartRate', v)}
          hint={hint('heart_rate', form.heartRate)}
        />
        <LabeledVital
          label="Respiratory rate"
          unit="/min"
          value={form.respiratoryRate}
          onChange={v => handleVital('respiratoryRate', v)}
          hint={hint('respiratory_rate', form.respiratoryRate)}
        />
      </div>

      {/* SpO2 */}
      <LabeledVital
        label="Oxygen saturation"
        unit="%"
        value={form.spo2}
        onChange={v => handleVital('spo2', v)}
        hint={hint('spo2', form.spo2)}
      />

      {/* Row: Weight + Height */}
      <div className="grid grid-cols-2 gap-4">
        <LabeledVital
          label="Weight"
          unit="kg"
          value={form.weight}
          onChange={v => handleVital('weight', v)}
        />
        <LabeledVital
          label="Height"
          unit="cm"
          value={form.height}
          onChange={v => handleVital('height', v)}
        />
      </div>

      {/* Auto BMI: a number only; adult categories do not apply to a child */}
      {form.bmi && (
        <div className="flex items-center gap-2 bg-slate-50 rounded-xl px-4 py-3">
          <span className="text-sm text-slate-500">BMI</span>
          <span className="text-lg font-semibold text-slate-800">{form.bmi}</span>
          <span className="ml-auto text-xs text-slate-400">Auto-calculated</span>
        </div>
      )}
    </div>
  )
}

function VitalInput({
  value, onChange, label,
}: {
  value: string; onChange: (v: string) => void; label: string
}) {
  return (
    <input
      type="number"
      inputMode="decimal"
      aria-label={label}
      value={value}
      onChange={e => onChange(e.target.value)}
      className="input-field flex-1 text-center text-lg font-semibold"
    />
  )
}

function LabeledVital({
  label, unit, value, onChange, hint,
}: {
  label: string; unit: string; value: string
  onChange: (v: string) => void
  hint?: React.ReactNode
}) {
  return (
    <div>
      <label className="block text-sm font-medium text-slate-700 mb-1.5">
        {label} <span className="text-slate-400 font-normal">{unit}</span>
        <input
          type="number"
          inputMode="decimal"
          value={value}
          onChange={e => onChange(e.target.value)}
          className="input-field mt-1.5 text-center text-lg font-semibold"
        />
      </label>
      {hint}
    </div>
  )
}
