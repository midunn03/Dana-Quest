import { useEffect, useSyncExternalStore } from 'react'
import englishQuestRecords from '../i18n/questContent.en.json'
import { getLocale } from '../i18n/locale'
import questRecords from './questCatalog.json'

export type QuestChallenge =
  | { type: 'text'; prompt: string; acceptedAnswers: string[]; placeholder?: string }
  | { type: 'single-choice'; prompt: string; options: { id: string; label: string }[]; correctOptionId: string }
  | { type: 'photo'; prompt: string }
  | { type: 'observation'; prompt: string; confirmationLabel: string }
  | { type: 'ordering'; prompt: string; items: { id: string; label: string }[]; correctOrder: string[] }
  | { type: 'matching'; prompt: string; pairs: { id: string; label: string; correctOptionId: string }[]; options: { id: string; label: string }[] }
  | { type: 'multi-select'; prompt: string; options: { id: string; label: string }[]; correctOptionIds: string[] }

export interface QuestCheckpoint {
  id: string
  title: string
  story: string
  instruction: string
  placeLabel: string
  position?: [number, number]
  challenge: QuestChallenge
  reward: { xp: number; coins: number }
  sourceUrls: string[]
  hint?: string
  feedback?: string
}

export interface Quest {
  id: string
  title: string
  summary: string
  city: 'Đà Nẵng'
  area: string
  startPosition: [number, number]
  estimatedMinutes: number
  catalogVersion?: number
  ending?: string
  nextQuestId?: string
  safetyNote: string
  checkpointOrder: string[]
  checkpoints: QuestCheckpoint[]
}

const staticQuests = questRecords as Quest[]
const staticById = new Map(staticQuests.map(quest => [quest.id, quest]))
const englishById = new Map((englishQuestRecords as Quest[]).map(quest => [quest.id, quest]))

let managedQuests: Quest[] | null = null
let snapshot: Quest[] = staticQuests
let requested = false
const listeners = new Set<() => void>()

function emit() {
  listeners.forEach(listener => listener())
}

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)
const str = (v: unknown, max = 5000) => typeof v === 'string' ? v.slice(0, max) : ''
const num = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)

function parseOptionList(raw: unknown): { id: string; label: string }[] {
  if (!Array.isArray(raw)) return []
  return raw.flatMap(item => {
    if (!isObj(item) || typeof item.id !== 'string' || !item.id.trim()) return []
    return [{ id: item.id, label: str(item.label, 300) || item.id }]
  })
}

function parseChallenge(raw: unknown): QuestChallenge | null {
  if (!isObj(raw) || typeof raw.type !== 'string') return null
  const prompt = str(raw.prompt)
  if (raw.type === 'text') {
    const acceptedAnswers = Array.isArray(raw.acceptedAnswers)
      ? raw.acceptedAnswers.filter((a): a is string => typeof a === 'string' && a.trim() !== '')
      : []
    const placeholder = str(raw.placeholder, 200)
    return { type: 'text', prompt, acceptedAnswers, ...(placeholder ? { placeholder } : {}) }
  }
  if (raw.type === 'single-choice') {
    return { type: 'single-choice', prompt, options: parseOptionList(raw.options), correctOptionId: str(raw.correctOptionId, 120) }
  }
  if (raw.type === 'multi-select') {
    const correctOptionIds = Array.isArray(raw.correctOptionIds)
      ? raw.correctOptionIds.filter((v): v is string => typeof v === 'string')
      : []
    return { type: 'multi-select', prompt, options: parseOptionList(raw.options), correctOptionIds }
  }
  if (raw.type === 'ordering') {
    const correctOrder = Array.isArray(raw.correctOrder)
      ? raw.correctOrder.filter((v): v is string => typeof v === 'string')
      : []
    return { type: 'ordering', prompt, items: parseOptionList(raw.items), correctOrder }
  }
  if (raw.type === 'matching') {
    const pairs = Array.isArray(raw.pairs) ? raw.pairs.flatMap(p => {
      if (!isObj(p) || typeof p.id !== 'string' || !p.id.trim()) return []
      return [{ id: p.id, label: str(p.label, 300) || p.id, correctOptionId: str(p.correctOptionId, 120) }]
    }) : []
    return { type: 'matching', prompt, pairs, options: parseOptionList(raw.options) }
  }
  if (raw.type === 'observation') {
    return { type: 'observation', prompt, confirmationLabel: str(raw.confirmationLabel, 200) || 'Tôi đã hoàn thành' }
  }
  if (raw.type === 'photo') {
    return { type: 'photo', prompt }
  }
  return null
}

export function parseQuestCatalog(raw: unknown): { managed: boolean; quests: Quest[] } {
  if (!isObj(raw)) return { managed: false, quests: [] }
  const managed = raw.managed === true
  const rawList = Array.isArray(raw.quests) ? raw.quests : []
  const parsed: Quest[] = []
  for (const item of rawList) {
    if (!isObj(item) || typeof item.id !== 'string' || !item.id.trim() || typeof item.title !== 'string' || !item.title.trim()) continue
    const pos = Array.isArray(item.startPosition) && item.startPosition.length >= 2 && num(item.startPosition[0]) && num(item.startPosition[1])
      ? [item.startPosition[0], item.startPosition[1]] as [number, number]
      : [16.0601, 108.2236] as [number, number]
    const rawCheckpoints = Array.isArray(item.checkpoints) ? item.checkpoints : []
    const checkpoints: QuestCheckpoint[] = []
    for (const cp of rawCheckpoints) {
      if (!isObj(cp) || typeof cp.id !== 'string' || !cp.id.trim()) continue
      const challenge = parseChallenge(cp.challenge)
      if (!challenge) continue
      const reward = isObj(cp.reward) ? cp.reward : {}
      const cpPos = Array.isArray(cp.position) && cp.position.length >= 2 && num(cp.position[0]) && num(cp.position[1])
        ? [cp.position[0], cp.position[1]] as [number, number]
        : undefined
      const hint = str(cp.hint)
      const feedback = str(cp.feedback)
      checkpoints.push({
        id: cp.id,
        title: str(cp.title, 200) || cp.id,
        story: str(cp.story),
        instruction: str(cp.instruction),
        placeLabel: str(cp.placeLabel, 240),
        ...(cpPos ? { position: cpPos } : {}),
        challenge,
        reward: {
          xp: num(reward.xp) && reward.xp >= 0 ? reward.xp : 0,
          coins: num(reward.coins) && reward.coins >= 0 ? reward.coins : 0,
        },
        sourceUrls: Array.isArray(cp.sourceUrls) ? cp.sourceUrls.filter((u): u is string => typeof u === 'string' && /^https?:\/\//.test(u)) : [],
        ...(hint ? { hint } : {}),
        ...(feedback ? { feedback } : {}),
      })
    }
    if (!checkpoints.length) continue
    const ending = str(item.ending)
    const nextQuestId = str(item.nextQuestId, 120)
    parsed.push({
      id: item.id,
      title: item.title,
      summary: str(item.summary),
      city: 'Đà Nẵng',
      area: str(item.area, 240),
      startPosition: pos,
      estimatedMinutes: num(item.estimatedMinutes) && item.estimatedMinutes >= 0 ? item.estimatedMinutes : 15,
      ...(num(item.catalogVersion) && item.catalogVersion > 1 ? { catalogVersion: item.catalogVersion } : {}),
      ...(ending ? { ending } : {}),
      ...(nextQuestId ? { nextQuestId } : {}),
      safetyNote: str(item.safetyNote),
      checkpointOrder: checkpoints.map(cp => cp.id),
      checkpoints,
    })
  }
  return { managed, quests: parsed }
}

export function isQuestsManaged(): boolean {
  return managedQuests !== null
}

export function getActiveQuests(): Quest[] {
  return managedQuests ?? staticQuests
}

export function applyQuestCatalogPayload(raw: unknown) {
  const parsed = parseQuestCatalog(raw)
  managedQuests = parsed.managed ? parsed.quests : null
  snapshot = getActiveQuests()
  emit()
}

export function _resetQuestCatalogForTests() {
  requested = false
  managedQuests = null
  snapshot = staticQuests
  emit()
}

function ensureQuestsLoaded() {
  if (requested || typeof fetch !== 'function') return
  requested = true
  fetch('/api/game/quests', { cache: 'no-store' })
    .then(r => { if (!r.ok) throw new Error('Quest catalog unavailable'); return r.json() })
    .then(raw => { if (raw) applyQuestCatalogPayload(raw) })
    .catch(() => { requested = false })
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}

function resolveLocalizedQuest(quest: Quest | undefined): Quest | undefined {
  if (!quest || getLocale() !== 'en') return quest
  if (!managedQuests) return englishById.get(quest.id) ?? quest
  const orig = staticById.get(quest.id)
  if (
    orig
    && orig.title === quest.title
    && orig.checkpoints.length === quest.checkpoints.length
    && orig.checkpoints[0]?.challenge.prompt === quest.checkpoints[0]?.challenge.prompt
  ) {
    return englishById.get(quest.id) ?? quest
  }
  return quest
}

// Resolve by the stable catalog ID on every read; live Django Admin quests override static catalog when active.
export const quests: Quest[] = new Proxy([] as Quest[], {
  get(_target, key, receiver) {
    const active = getActiveQuests()
    if (typeof key === 'string' && /^\d+$/.test(key)) {
      return resolveLocalizedQuest(active[Number(key)])
    }
    if (key === Symbol.iterator) {
      return function* () {
        for (const q of getActiveQuests()) {
          const item = resolveLocalizedQuest(q)
          if (item) yield item
        }
      }
    }
    const value = Reflect.get(active, key, receiver)
    return typeof value === 'function' ? value.bind(receiver) : value
  },
  has(_target, key) {
    return Reflect.has(getActiveQuests(), key)
  },
  ownKeys() {
    return Reflect.ownKeys(getActiveQuests())
  },
  getOwnPropertyDescriptor(_target, key) {
    return Reflect.getOwnPropertyDescriptor(getActiveQuests(), key)
  },
})

export const getQuest = (id: string) => quests.find(quest => quest.id === id)

/** Danh sách Quest hiện hoạt (tự đồng bộ từ Django Admin khi backend đang chạy). */
export function useQuests(): Quest[] {
  useEffect(() => { ensureQuestsLoaded() }, [])
  return useSyncExternalStore(subscribe, () => snapshot, () => snapshot)
}
