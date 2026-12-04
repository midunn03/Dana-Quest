import { localized } from '../i18n/locale'
import catalog from '../../shared/city-events.json'
import { occurrenceFor, type EventRecurrence } from '../../shared/event-policy.mjs'

export interface CityEvent {
  id: string
  title: string
  summary: string
  location: string
  scheduleLabel: string
  startAt?: string
  endAt?: string
  destinationId?: string
  reminderMinutes?: number
  recurring?: 'dragon-weekend'
  recurrence?: EventRecurrence
  sourceUrl: string
  status: 'confirmed' | 'expected' | 'cancelled'
  category: string
  area: string
  price: string
  image: string
  imageUrl?: string
  tips: string
  allDay?: boolean
}

export const cityEvents = localized(catalog as CityEvent[])
export const getCityEvent = (id: string) => cityEvents.find(event => event.id === id)
export function nextEventOccurrence(event: CityEvent, from = new Date()) {
  const occurrence = occurrenceFor(event, from.getTime())
  return occurrence && occurrence.start > from.getTime() ? new Date(occurrence.start) : null
}

const safeMediaUrl = (value: unknown) => typeof value === 'string' && /^(\/[^/]|https?:\/\/)/.test(value) ? value : ''
const safeHttpUrl = (value: unknown) => typeof value === 'string' && /^https?:\/\//.test(value) ? value : ''

/** Đường dẫn ảnh bìa sự kiện (ưu tiên ảnh upload từ Django Admin, sau đó tới /photos/<slug>.jpg). */
export function resolveEventImage(event: Pick<CityEvent, 'image' | 'imageUrl'>): string {
  const uploaded = safeMediaUrl(event.imageUrl)
  if (uploaded) return uploaded
  const raw = safeMediaUrl(event.image)
  if (raw) return raw
  const slug = typeof event.image === 'string' ? event.image.trim() : ''
  return slug ? `${import.meta.env.BASE_URL}photos/${slug}.jpg` : ''
}

function parseRecurrence(raw: unknown): EventRecurrence | undefined {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return undefined
  const value = raw as Record<string, unknown>
  const weekdays = Array.isArray(value.weekdays)
    ? value.weekdays.filter((d): d is number => typeof d === 'number' && Number.isInteger(d) && d >= 0 && d <= 6)
    : []
  const startMinutes = typeof value.startMinutes === 'number' && Number.isFinite(value.startMinutes) ? value.startMinutes : 0
  const endMinutes = typeof value.endMinutes === 'number' && Number.isFinite(value.endMinutes) ? value.endMinutes : 1439
  return {
    weekdays,
    startMinutes,
    endMinutes,
    ...(typeof value.startDate === 'string' && value.startDate ? { startDate: value.startDate } : {}),
    ...(typeof value.endDate === 'string' && value.endDate ? { endDate: value.endDate } : {}),
    ...(value.allDay === true ? { allDay: true } : {}),
  }
}

/** Phân tích và kiểm tra an toàn danh mục sự kiện từ Django API (/api/events/catalog). */
export function parseEventCatalog(raw: unknown): { managed: boolean; items: CityEvent[] } {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return { managed: false, items: [] }
  const payload = raw as Record<string, unknown>
  const managed = payload.managed === true
  const rawItems = Array.isArray(payload.items) ? payload.items : []
  const items: CityEvent[] = []
  for (const entry of rawItems) {
    if (!entry || typeof entry !== 'object' || Array.isArray(entry)) continue
    const item = entry as Record<string, unknown>
    const id = typeof item.id === 'string' ? item.id.trim() : ''
    const title = typeof item.title === 'string' ? item.title.trim() : ''
    if (!id || !title) continue
    const status = item.status === 'confirmed' || item.status === 'expected' || item.status === 'cancelled'
      ? item.status
      : 'confirmed'
    const imageUrl = safeMediaUrl(item.imageUrl)
    const recurrence = parseRecurrence(item.recurrence)
    items.push({
      id,
      title,
      summary: typeof item.summary === 'string' ? item.summary : '',
      location: typeof item.location === 'string' && item.location.trim() ? item.location : 'Đà Nẵng',
      scheduleLabel: typeof item.scheduleLabel === 'string' ? item.scheduleLabel : '',
      ...(typeof item.startAt === 'string' && item.startAt ? { startAt: item.startAt } : {}),
      ...(typeof item.endAt === 'string' && item.endAt ? { endAt: item.endAt } : {}),
      ...(typeof item.destinationId === 'string' && item.destinationId ? { destinationId: item.destinationId } : {}),
      ...(item.recurring === 'dragon-weekend' ? { recurring: 'dragon-weekend' as const } : {}),
      ...(recurrence ? { recurrence } : {}),
      sourceUrl: safeHttpUrl(item.sourceUrl),
      status,
      category: typeof item.category === 'string' && item.category.trim() ? item.category : 'Khác',
      area: typeof item.area === 'string' && item.area.trim() ? item.area : 'Đà Nẵng',
      price: typeof item.price === 'string' && item.price.trim() ? item.price : 'Kiểm tra nguồn',
      image: typeof item.image === 'string' ? item.image : '',
      ...(imageUrl ? { imageUrl } : {}),
      tips: typeof item.tips === 'string' ? item.tips : '',
      ...(item.allDay === true ? { allDay: true } : {}),
    })
  }
  return { managed, items }
}
