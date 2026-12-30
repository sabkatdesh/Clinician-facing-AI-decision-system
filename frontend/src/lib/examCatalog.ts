// The pediatric / IMCI examination items. The pediatrician's changes belong here, not in the screens.
// Draft list: AI-reviewed only (ADR 0023), not reviewed by a pediatrician.
//
// Every item is worded as a sign, so "absent" always means "examined, not there".
import type { ExamSystem } from '../api/pipeline'

export interface ExamItem {
  code: string
  system: string
  label: string
  /** Under "More": shown on request and never filled by "All normal". */
  more?: boolean
  /** Asked, or needs an instrument or a measurement: shown with the rest, never filled by "All normal". */
  byHand?: boolean
  /** Choices that describe a present sign. */
  options?: string[]
  /** A number that goes with the sign. */
  measure?: { unit: string; suffix?: string }
  /** A value to type, not a sign: "All normal" leaves it alone. */
  measureOnly?: boolean
  /** Not asked from this age on. */
  maxAgeMonths?: number
}

export interface ExamSection {
  id: string
  title: string
  /** The recommendation's code for this section, if it has one. */
  examSystem?: ExamSystem
  items: ExamItem[]
}

type Extra = Partial<Omit<ExamItem, 'code' | 'system' | 'label'>>

const group =
  (prefix: string, system: string) =>
  (key: string, label: string, extra: Extra = {}): ExamItem => ({ code: `${prefix}.${key}`, system, label, ...extra })

const danger = group('danger', 'Danger signs')
const circ = group('circulation', 'Circulation')
const rs = group('rs', 'RS')
const cvs = group('cvs', 'CVS')
const cns = group('cns', 'CNS')
const git = group('git', 'GIT')
const skin = group('skin', 'Skin')
const ent = group('ent', 'ENT')
const eyes = group('eyes', 'Eyes')
const gus = group('gus', 'GUS')
const msk = group('msk', 'MSK')
const nutrition = group('nutrition', 'Nutrition')

export const SECTIONS: ExamSection[] = [
  {
    id: 'danger',
    title: 'Danger signs (IMCI)',
    items: [
      danger('cannot_drink', 'Unable to drink or breastfeed', { byHand: true }),
      danger('vomits_all', 'Vomits everything', { byHand: true }),
      danger('convulsions', 'Convulsions', { byHand: true }),
      danger('lethargic', 'Lethargic or unconscious'),
      danger('avpu', 'AVPU below Alert', { options: ['responds to voice', 'responds to pain', 'unresponsive'] }),
      danger('convulsing_now', 'Convulsing now'),
      danger('cyanosis', 'Central cyanosis'),
      danger('not_feeding', 'Not feeding well', { byHand: true, maxAgeMonths: 2 }),
      danger('less_movement', 'Moves only when stimulated, or not at all', { maxAgeMonths: 2 }),
      danger('apnoea', 'Apnoea', { byHand: true, maxAgeMonths: 2 }),
    ],
  },
  {
    id: 'RS',
    title: 'Respiratory system',
    examSystem: 'RS',
    items: [
      rs('chest_indrawing', 'Lower chest wall indrawing', { options: ['mild', 'severe'] }),
      rs('nasal_flaring', 'Nasal flaring'),
      rs('grunting', 'Grunting'),
      rs('stridor', 'Stridor', { options: ['when calm', 'only when upset'] }),
      rs('wheeze', 'Wheeze', { options: ['expiratory', 'inspiratory', 'both phases'] }),
      rs('crackles', 'Crackles', { options: ['fine', 'coarse'] }),
      rs('air_entry', 'Reduced air entry', { options: ['right', 'left', 'both sides'] }),
      rs('percussion', 'Abnormal percussion note', { more: true, options: ['dull', 'hyperresonant'] }),
    ],
  },
  {
    id: 'CVS',
    title: 'Cardiovascular system',
    examSystem: 'CVS',
    items: [
      cvs('murmur', 'Heart murmur', { options: ['systolic', 'diastolic', 'continuous'] }),
      cvs('gallop', 'Gallop rhythm'),
      cvs('oedema', 'Oedema', { options: ['feet', 'face', 'generalised'] }),
      cvs('jvp', 'Raised JVP', { more: true }),
      cvs('irregular_pulse', 'Irregular pulse', { more: true }),
    ],
  },
  {
    id: 'CNS',
    title: 'Nervous system',
    examSystem: 'CNS',
    items: [
      cns('neck_stiffness', 'Neck stiffness'),
      cns('fontanelle', 'Bulging fontanelle', { maxAgeMonths: 18 }),
      cns('tone', 'Abnormal tone', { options: ['floppy', 'stiff'] }),
      cns('focal_weakness', 'Focal weakness', { options: ['right', 'left'] }),
      cns('kernig', 'Positive Kernig sign', { more: true }),
      cns('pupils', 'Abnormal pupils', { more: true, options: ['sluggish', 'fixed', 'unequal'] }),
    ],
  },
  {
    id: 'GIT',
    title: 'Abdomen',
    examSystem: 'GIT',
    items: [
      git('distension', 'Abdominal distension'),
      git('tenderness', 'Abdominal tenderness', {
        options: ['right upper', 'right lower', 'epigastric', 'generalised'],
      }),
      git('guarding', 'Guarding or rigidity'),
      git('hepatomegaly', 'Enlarged liver', { measure: { unit: 'cm', suffix: 'below costal margin' } }),
      git('splenomegaly', 'Enlarged spleen', { measure: { unit: 'cm', suffix: 'below costal margin' } }),
      git('ascites', 'Ascites'),
      git('bowel_sounds', 'Abnormal bowel sounds', { more: true, options: ['increased', 'decreased', 'absent'] }),
      git('umbilicus', 'Red or discharging umbilicus', { maxAgeMonths: 2 }),
    ],
  },
  {
    id: 'circulation',
    title: 'Hydration and circulation',
    items: [
      circ('sunken_eyes', 'Sunken eyes'),
      circ('skin_pinch', 'Slow skin pinch', { options: ['slow', 'very slow (over 2 s)'] }),
      circ('cap_refill', 'Capillary refill over 2 s', { options: ['2 to 3 s', 'over 3 s'] }),
      circ('cold_hands', 'Cold hands and feet'),
      circ('weak_pulse', 'Weak, fast pulse'),
      circ('restless', 'Restless or irritable'),
      circ('drinks_eagerly', 'Drinks eagerly, thirsty', { byHand: true }),
    ],
  },
  {
    id: 'skin_ent',
    title: 'Skin, ENT and eyes',
    items: [
      skin('rash', 'Rash', { options: ['maculopapular', 'vesicular', 'petechial', 'urticarial'] }),
      skin('bleeding', 'Petechiae or bleeding'),
      skin('pallor', 'Palmar pallor', { options: ['some', 'severe'] }),
      skin('jaundice', 'Jaundice', { options: ['eyes or skin', 'palms and soles'] }),
      skin('pustules', 'Skin pustules', { maxAgeMonths: 2 }),
      ent('ear_discharge', 'Ear discharge', { byHand: true }),
      ent('red_eardrum', 'Red eardrum', { byHand: true }),
      ent('mastoid', 'Tender swelling behind the ear'),
      ent('red_throat', 'Red throat', { byHand: true }),
      ent('tonsil_exudate', 'Tonsillar exudate or membrane', { byHand: true }),
      ent('mouth_ulcers', 'Mouth ulcers or thrush', { byHand: true }),
      eyes('discharge', 'Red or discharging eyes'),
      eyes('cloudy_cornea', 'Cloudy cornea'),
    ],
  },
  {
    id: 'GUS',
    title: 'Genitourinary system',
    examSystem: 'GUS',
    items: [
      gus('flank', 'Flank tenderness', { options: ['right', 'left', 'both sides'] }),
      gus('suprapubic', 'Suprapubic tenderness'),
      gus('bladder', 'Distended bladder', { more: true }),
    ],
  },
  {
    id: 'MSK',
    title: 'Joints and muscles',
    examSystem: 'MSK',
    items: [
      msk('swelling', 'Joint swelling', { options: ['one joint', 'several joints'] }),
      msk('warmth', 'Warm or red joint'),
      msk('limited', 'Painful or limited movement'),
    ],
  },
  {
    id: 'nutrition',
    title: 'Nutrition',
    items: [
      nutrition('wasting', 'Visible severe wasting', { byHand: true }),
      nutrition('oedema', 'Oedema of both feet', { byHand: true }),
      nutrition('muac', 'Mid-upper arm circumference', { measure: { unit: 'cm' }, measureOnly: true }),
    ],
  },
]

export function visibleItems(section: ExamSection, ageMonths: number | null): ExamItem[] {
  return section.items.filter((i) => i.maxAgeMonths === undefined || ageMonths === null || ageMonths < i.maxAgeMonths)
}
