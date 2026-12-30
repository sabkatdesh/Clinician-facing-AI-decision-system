import assert from 'node:assert/strict'
import { describe, test } from 'vitest'
import { SECTIONS, visibleItems } from '../src/lib/examCatalog.ts'
import { markNormal, toFindings, undoNormal, type ExamValues } from '../src/lib/examPayload.ts'

const section = (id: string) => SECTIONS.find((s) => s.id === id)!

describe('exam payload', () => {
  test('untouched is not sent', () => {
    assert.deepEqual(toFindings({}, {}, 12), [])
  })

  test('a tapped sign carries its code, system, label and detail', () => {
    const values: ExamValues = {
      'rs.wheeze': { status: 'absent' },
      'rs.chest_indrawing': { status: 'present', detail: 'severe' },
      'git.hepatomegaly': { status: 'present', measure: '3' },
      'nutrition.muac': { status: 'present', measure: '11.2' },
    }
    assert.deepEqual(toFindings(values, {}, 12), [
      { code: 'rs.chest_indrawing', system: 'RS', label: 'Lower chest wall indrawing', status: 'present', value: 'severe' },
      { code: 'rs.wheeze', system: 'RS', label: 'Wheeze', status: 'absent' },
      { code: 'git.hepatomegaly', system: 'GIT', label: 'Enlarged liver', status: 'present', value: '3 cm below costal margin' },
      { code: 'nutrition.muac', system: 'Nutrition', label: 'Mid-upper arm circumference', status: 'present', value: '11.2 cm' },
    ])
  })

  test('an absent sign never carries a detail, and an empty measure is not sent', () => {
    const values: ExamValues = {
      'rs.wheeze': { status: 'absent', detail: 'expiratory' },
      'nutrition.muac': { status: 'present', measure: ' ' },
    }
    assert.deepEqual(toFindings(values, {}, 12), [
      { code: 'rs.wheeze', system: 'RS', label: 'Wheeze', status: 'absent' },
    ])
  })

  test('other text is one present finding per section', () => {
    assert.deepEqual(toFindings({}, { RS: ' barking cough ', CVS: '  ' }, 12), [
      { code: 'rs.other', system: 'RS', label: 'barking cough', status: 'present' },
    ])
  })

  test('a sign that does not apply at this age is neither shown nor sent', () => {
    const codes = (age: number | null) => visibleItems(section('CNS'), age).map((i) => i.code)
    assert.ok(codes(10).includes('cns.fontanelle'))
    assert.ok(codes(null).includes('cns.fontanelle'))
    assert.ok(!codes(18).includes('cns.fontanelle'))
    assert.deepEqual(toFindings({ 'cns.fontanelle': { status: 'present' } }, {}, 30), [])
  })

  test('codes are unique and danger signs come first', () => {
    const codes = SECTIONS.flatMap((s) => s.items.map((i) => i.code))
    assert.equal(new Set(codes).size, codes.length)
    assert.equal(SECTIONS[0].id, 'danger')
  })
})

describe('all normal', () => {
  test('marks only untouched core signs, keeps tapped ones', () => {
    const before: ExamValues = { 'rs.wheeze': { status: 'present' } }
    const { values, marked } = markNormal(before, section('RS'), 12)
    assert.equal(values['rs.wheeze'].status, 'present')
    assert.equal(values['rs.crackles'].status, 'absent')
    assert.ok(marked.includes('rs.crackles'))
    assert.ok(!marked.includes('rs.wheeze'))
    assert.equal(values['rs.percussion'], undefined) // under "More"
  })

  test('never fills a measurement or a hidden sign', () => {
    assert.equal(markNormal({}, section('nutrition'), 12).values['nutrition.muac'], undefined)
    assert.equal(markNormal({}, section('CNS'), 30).values['cns.fontanelle'], undefined)
  })

  test('undo clears what it marked, not what the doctor changed since', () => {
    const { values, marked } = markNormal({}, section('RS'), 12)
    const changed: ExamValues = { ...values, 'rs.crackles': { status: 'present' } }
    assert.deepEqual(undoNormal(changed, marked), { 'rs.crackles': { status: 'present' } })
  })
})

describe('all normal leaves what was not looked at (AI review)', () => {
  test('never fills an asked question, an instrument sign or wasting', () => {
    for (const id of ['danger', 'skin_ent', 'nutrition']) {
      const { values } = markNormal({}, section(id), 12)
      for (const code of ['danger.cannot_drink', 'danger.vomits_all', 'danger.convulsions', 'ent.ear_discharge',
        'ent.red_eardrum', 'ent.red_throat', 'ent.tonsil_exudate', 'nutrition.wasting', 'nutrition.oedema']) {
        assert.equal(values[code], undefined, code)
      }
    }
  })

  test('young infant signs are asked only under 2 months', () => {
    const codes = (age: number) => visibleItems(section('danger'), age).map((i) => i.code)
    assert.ok(codes(1).includes('danger.apnoea'))
    assert.ok(!codes(2).includes('danger.apnoea'))
  })
})
