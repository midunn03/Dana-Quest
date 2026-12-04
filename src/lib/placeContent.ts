import { useEffect, useSyncExternalStore } from 'react'
import {
  getActiveDestinations,
  getStaticDestination,
  setManagedDestinations,
  type Destination,
  type DestinationCategory,
} from '../data/destinations'

/** Ảnh dán xuống mặt đất: tâm (lat,lng), kích thước ngoài đời (mét) và góc xoay (độ). */
export interface GroundInfo { lat: number; lng: number; widthM: number; heightM: number; rotation: number }
export interface PlaceSpriteInfo { url: string; meters: number; ground?: GroundInfo }
export interface AdminPhoto { url: string; caption: string; credit: string; sourceUrl?: string }
/** Nội dung trang chi tiết do admin (Django) viết cho từng địa điểm. */
export interface AdminContent {
  description: string; detail: string; highlight: string; activities: string[]
  hours: string; hoursNote: string; tip: string; address: string; photos: AdminPhoto[]
}
export interface PlaceData { sprites: Record<string, PlaceSpriteInfo>; content: Record<string, AdminContent> }
export interface ParsedPlaceCatalog extends PlaceData {
  managed: boolean
  places: Destination[]
}
export interface PlaceCatalogState {
  destinations: Destination[]
  managed: boolean
  loading: boolean
}

const VALID_CATEGORIES = new Set<DestinationCategory>([
  'landmark', 'museum', 'park', 'beach', 'pagoda', 'nature', 'heritage', 'food', 'legacy',
])

const isObject = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value)
const text = (value: unknown, max = 5000) => typeof value === 'string' ? value.slice(0, max) : ''
const finite = (value: unknown): value is number => typeof value === 'number' && Number.isFinite(value)
// Chỉ nhận đường dẫn ảnh do máy chủ của mình trả về (hoặc https), không nhận javascript: hay data:
const safeUrl = (value: unknown) => typeof value === 'string' && /^(\/[^/]|https?:\/\/)/.test(value) ? value : ''
const safeHttpUrl = (value: unknown) => typeof value === 'string' && /^https?:\/\//.test(value) ? value : ''

export function parseGround(raw: unknown): GroundInfo | undefined {
  if (!isObject(raw)) return undefined
  const { lat, lng, widthM, heightM, rotation } = raw
  if (!finite(lat) || !finite(lng) || !finite(widthM) || !finite(heightM) || widthM <= 0 || heightM <= 0) return undefined
  if (Math.abs(lat) > 90 || Math.abs(lng) > 180) return undefined
  return { lat, lng, widthM, heightM, rotation: finite(rotation) ? rotation : 0 }
}

export function parsePlaceCatalog(raw: unknown): ParsedPlaceCatalog {
  const data: ParsedPlaceCatalog = { managed: false, places: [], sprites: {}, content: {} }
  if (!isObject(raw)) return data
  data.managed = raw.managed === true

  if (isObject(raw.items)) {
    for (const [id, item] of Object.entries(raw.items)) {
      if (!isObject(item) || ['__proto__', 'constructor', 'prototype'].includes(id)) continue
      const url = safeUrl(item.url)
      if (!url) continue
      const ground = parseGround(item.ground)
      data.sprites[id] = { url, meters: finite(item.meters) && item.meters > 0 ? item.meters : 200, ...(ground ? { ground } : {}) }
    }
  }

  const records: [string, unknown][] = Array.isArray(raw.places)
    ? raw.places.flatMap(item => isObject(item) && typeof item.id === 'string' ? [[item.id, item] as [string, unknown]] : [])
    : []

  for (const [id, item] of records) {
    if (!isObject(item) || !id.trim() || ['__proto__', 'constructor', 'prototype'].includes(id)) continue
    const photos = Array.isArray(item.photos) ? item.photos.flatMap((photo): AdminPhoto[] => {
      if (!isObject(photo)) return []
      const url = safeUrl(photo.url)
      if (!url) return []
      const sourceUrl = safeHttpUrl(photo.sourceUrl)
      return [{ url, caption: text(photo.caption, 200), credit: text(photo.credit, 200), ...(sourceUrl ? { sourceUrl } : {}) }]
    }) : []

    const activities = Array.isArray(item.activities)
      ? item.activities.filter((line): line is string => typeof line === 'string' && line.trim() !== '').map(line => line.slice(0, 300))
      : []

    data.content[id] = {
      description: text(item.description),
      detail: text(item.detail),
      highlight: text(item.highlight, 200),
      activities,
      hours: text(item.hours, 200),
      hoursNote: text(item.hoursNote),
      tip: text(item.tip),
      address: text(item.address, 300),
      photos,
    }

    const lat = item.lat
    const lng = item.lng
    if (finite(lat) && finite(lng) && Math.abs(lat) <= 90 && Math.abs(lng) <= 180) {
      const fallback = getStaticDestination(id)
      const rawCategory = typeof item.category === 'string' ? item.category : ''
      const category: DestinationCategory = VALID_CATEGORIES.has(rawCategory as DestinationCategory)
        ? (rawCategory as DestinationCategory)
        : (fallback?.category ?? 'landmark')
      const name = text(item.name, 140).trim() || fallback?.name || id
      const area = text(item.area, 200).trim()
      const address = text(item.address, 300).trim()
      const tags = Array.isArray(item.tags)
        ? item.tags.filter((tag): tag is string => typeof tag === 'string' && tag.trim() !== '').map(tag => tag.trim().slice(0, 80))
        : (fallback?.tags ?? [])
      const primaryPhoto = photos[0]
      const sourceUrl = safeHttpUrl(item.sourceUrl) || fallback?.sourceUrl || ''
      const coordinateSourceUrl = safeHttpUrl(item.coordinateSourceUrl) || fallback?.coordinateSourceUrl || sourceUrl
      const coordinateNote = text(item.coordinateNote, 300).trim() || fallback?.coordinateNote
      const verificationNote = text(item.verificationNote, 300).trim() || fallback?.verificationNote

      data.places.push({
        id,
        name,
        position: [lat, lng],
        location: address || area || fallback?.location || 'Đà Nẵng',
        category,
        tags,
        description: text(item.description) || fallback?.description || '',
        detail: text(item.detail) || fallback?.detail || '',
        suggestedActivities: activities.length ? activities : (fallback?.suggestedActivities ?? []),
        featuredScore: finite(item.featuredScore) ? Math.max(0, Math.min(100, item.featuredScore)) : (fallback?.featuredScore ?? 50),
        highlightReason: text(item.highlight, 200).trim() || fallback?.highlightReason || area || name,
        markerAsset: fallback?.markerAsset ?? '',
        markerMeters: finite(item.markerMeters) && item.markerMeters > 0 ? item.markerMeters : fallback?.markerMeters,
        sourceUrl,
        coordinateSourceUrl,
        photo: primaryPhoto?.url ?? fallback?.photo,
        photoCredit: primaryPhoto?.credit || fallback?.photoCredit,
        photoSourceUrl: primaryPhoto?.sourceUrl || fallback?.photoSourceUrl,
        ...(coordinateNote ? { coordinateNote } : {}),
        ...(fallback?.activityAvailability ? { activityAvailability: fallback.activityAvailability } : {}),
        ...(verificationNote ? { verificationNote } : {}),
      })
    }
  }

  if (isObject(raw.content)) {
    for (const [id, item] of Object.entries(raw.content)) {
      if (!isObject(item) || ['__proto__', 'constructor', 'prototype'].includes(id)) continue
      const photos = Array.isArray(item.photos) ? item.photos.flatMap((photo): AdminPhoto[] => {
        if (!isObject(photo)) return []
        const url = safeUrl(photo.url)
        if (!url) return []
        const sourceUrl = safeHttpUrl(photo.sourceUrl)
        return [{ url, caption: text(photo.caption, 200), credit: text(photo.credit, 200), ...(sourceUrl ? { sourceUrl } : {}) }]
      }) : []
      data.content[id] = {
        description: text(item.description),
        detail: text(item.detail),
        highlight: text(item.highlight, 200),
        activities: Array.isArray(item.activities) ? item.activities.filter((line): line is string => typeof line === 'string' && line.trim() !== '').map(line => line.slice(0, 300)) : [],
        hours: text(item.hours, 200),
        hoursNote: text(item.hoursNote),
        tip: text(item.tip),
        address: text(item.address, 300),
        photos,
      }
    }
  }

  return data
}

export function parsePlaceData(raw: unknown): PlaceData {
  const { sprites, content } = parsePlaceCatalog(raw)
  return { sprites, content }
}

let snapshot: PlaceData = { sprites: {}, content: {} }
let catalogState: PlaceCatalogState = { destinations: getActiveDestinations(), managed: false, loading: false }
let requested = false
const listeners = new Set<() => void>()

function emit() {
  listeners.forEach(listener => listener())
}

export function applyPlaceCatalogPayload(raw: unknown) {
  const parsed = parsePlaceCatalog(raw)
  snapshot = { sprites: parsed.sprites, content: parsed.content }
  setManagedDestinations(parsed.managed ? parsed.places : null)
  catalogState = {
    destinations: getActiveDestinations(),
    managed: parsed.managed,
    loading: false,
  }
  emit()
}

function ensureLoaded() {
  if (requested || typeof fetch !== 'function') return
  requested = true
  catalogState = { ...catalogState, loading: true }
  emit()
  fetch('/api/pixel/places', { cache: 'no-store' })
    .then(r => { if (!r.ok) throw new Error('Place content unavailable'); return r.json() })
    .then(raw => {
      if (!raw) {
        catalogState = { ...catalogState, loading: false }
        emit()
        return
      }
      applyPlaceCatalogPayload(raw)
    })
    .catch(() => {
      requested = false
      catalogState = { ...catalogState, loading: false }
      emit()
    })
}

export function _resetPlaceCatalogForTests() {
  requested = false
  snapshot = { sprites: {}, content: {} }
  setManagedDestinations(null)
  catalogState = { destinations: getActiveDestinations(), managed: false, loading: false }
  emit()
}

const subscribe = (listener: () => void) => { listeners.add(listener); return () => { listeners.delete(listener) } }

export function resolvePlacePhotoUrl(photo?: string): string {
  if (!photo || typeof photo !== 'string') return ''
  if (/^https?:\/\//.test(photo) || photo.startsWith('/media/')) return photo
  return `${import.meta.env.BASE_URL}${photo.replace(/^\//, '')}`
}

/** Dữ liệu địa điểm do admin cài đặt. Chưa tải được thì rỗng (giao diện dùng nội dung mặc định). */
export function usePlaceData(): PlaceData {
  useEffect(() => { ensureLoaded() }, [])
  return useSyncExternalStore(subscribe, () => snapshot, () => snapshot)
}

/** Danh sách địa điểm đang hoạt động (tự động đồng bộ từ Django Admin khi backend chạy). */
export function useDestinations(): Destination[] {
  useEffect(() => { ensureLoaded() }, [])
  return useSyncExternalStore(subscribe, () => catalogState.destinations, () => catalogState.destinations)
}

export function usePlaceCatalogState(): PlaceCatalogState {
  useEffect(() => { ensureLoaded() }, [])
  return useSyncExternalStore(subscribe, () => catalogState, () => catalogState)
}
