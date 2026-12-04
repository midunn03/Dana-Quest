import { localized } from '../i18n/locale'
import destinationRecords from './destinations.json'
import historicRecords from './historicalDestinations.json'

export type DestinationCategory = 'landmark' | 'museum' | 'park' | 'beach' | 'pagoda' | 'nature' | 'heritage' | 'food' | 'legacy'
export type ActivityAvailability = 'unknown' | 'verified'

export interface Destination {
  id: string
  name: string
  position: [number, number]
  location: string
  category: DestinationCategory
  tags: string[]
  description: string
  detail: string
  suggestedActivities: string[]
  featuredScore: number
  highlightReason: string
  markerAsset: string
  /** Ghim đại diện cho bao nhiêu mét ngoài đời; quyết định kích thước khi zoom (mặc định 70). */
  markerMeters?: number
  sourceUrl: string
  coordinateSourceUrl: string
  photo?: string
  photoCredit?: string
  photoSourceUrl?: string
  coordinateNote?: string
  activityAvailability?: ActivityAvailability
  verificationNote?: string
}

type DestinationRecord = Omit<Destination, 'position'> & { position: number[] }

function normalizeDestinations(records: DestinationRecord[]): Destination[] {
  return localized(records.map(record => ({
    ...record,
    position: record.position as [number, number],
  })))
}

// Static fallback catalog shipped in the bundle; overridden live when Django Admin manages places.
export const staticDestinations = normalizeDestinations(destinationRecords as unknown as DestinationRecord[])
const staticById = new Map(staticDestinations.map(place => [place.id, place]))
export const historicalDestinations = normalizeDestinations(historicRecords as unknown as DestinationRecord[])

let managedDestinations: Destination[] | null = null

export function setManagedDestinations(items: Destination[] | null) {
  managedDestinations = items
}

export function isDestinationsManaged() {
  return managedDestinations !== null
}

export function getActiveDestinations(): Destination[] {
  return managedDestinations ?? staticDestinations
}

export function getStaticDestination(id: string): Destination | undefined {
  return staticById.get(id)
}

export function isStaticDestinationId(id: string): boolean {
  return staticById.has(id)
}

// Active records feed the map, discovery and search via live Proxy; historic records keep older progress readable.
export const destinations: Destination[] = new Proxy([] as Destination[], {
  get(_target, prop) {
    const active = getActiveDestinations()
    const value = Reflect.get(active, prop, active)
    return typeof value === 'function' ? value.bind(active) : value
  },
  has(_target, prop) {
    return Reflect.has(getActiveDestinations(), prop)
  },
  ownKeys() {
    return Reflect.ownKeys(getActiveDestinations())
  },
  getOwnPropertyDescriptor(_target, prop) {
    return Reflect.getOwnPropertyDescriptor(getActiveDestinations(), prop)
  },
})

export const getActiveDestination = (id: string) => getActiveDestinations().find(place => place.id === id)
export const getDestination = (id: string) =>
  getActiveDestinations().find(place => place.id === id)
  ?? staticById.get(id)
  ?? historicalDestinations.find(place => place.id === id)

export const categoryLabels: Record<DestinationCategory, string> = localized({
  landmark: "Kiến trúc",
  museum: "Bảo tàng",
  park: "Công viên",
  beach: "Biển",
  pagoda: "Chùa",
  nature: "Thiên nhiên",
  heritage: "Di tích",
  food: "Ẩm thực / Đặc sản",
  legacy: "Lưu trữ",
})
