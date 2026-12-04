/**
 * Lightweight bridge for Node middleware to read live Django Admin catalogs
 * (/api/pixel/places and /api/events/catalog) with short TTL caching and safe fallback.
 */
const DEFAULT_TTL_MS = 5_000
const DEFAULT_TIMEOUT_MS = 1_500

function isTestRuntime() {
  return Boolean(process.env.VITEST || process.env.NODE_ENV === 'test')
}

export function createDjangoCatalogClient({
  host = process.env.DJANGO_HOST ?? '127.0.0.1',
  port = Number(process.env.DJANGO_PORT ?? 8000),
  ttlMs = DEFAULT_TTL_MS,
  timeoutMs = DEFAULT_TIMEOUT_MS,
  fetchImpl,
  enabled,
} = {}) {
  const active = enabled ?? (Boolean(fetchImpl) || !isTestRuntime())
  const doFetch = fetchImpl ?? fetch
  const cache = {
    places: { at: 0, value: null, pending: null },
    events: { at: 0, value: null, pending: null },
    quests: { at: 0, value: null, pending: null },
  }

  async function load(key, pathname, parse) {
    if (!active || typeof doFetch !== 'function') return null
    const slot = cache[key]
    if (Date.now() - slot.at < ttlMs && slot.at > 0) return slot.value
    if (slot.pending) return slot.pending
    const task = (async () => {
      try {
        const res = await doFetch(`http://${host}:${port}${pathname}`, {
          headers: { Accept: 'application/json' },
          signal: AbortSignal.timeout(timeoutMs),
        })
        if (!res.ok) return slot.value
        const data = await res.json()
        const parsed = parse(data)
        slot.value = parsed
        slot.at = Date.now()
        return parsed
      } catch {
        slot.at = Date.now()
        return slot.value
      } finally {
        slot.pending = null
      }
    })()
    slot.pending = task
    return task
  }

  return {
    async getPlaces() {
      return load('places', '/api/pixel/places', data => {
        if (!data || data.managed !== true || !Array.isArray(data.places)) return null
        return data.places
          .filter(item => item && typeof item.id === 'string' && Number.isFinite(item.lat) && Number.isFinite(item.lng))
          .map(item => ({
            id: item.id,
            name: typeof item.name === 'string' ? item.name : item.id,
            position: [item.lat, item.lng],
            location: item.address || item.area || 'Đà Nẵng',
            category: item.category || 'landmark',
            featuredScore: Number.isFinite(item.featuredScore) ? item.featuredScore : 50,
            highlightReason: item.highlight || item.area || item.name || '',
          }))
      })
    },
    async getEvents() {
      return load('events', '/api/events/catalog', data => {
        if (!data || data.managed !== true || !Array.isArray(data.items)) return null
        return data.items.filter(item => item && typeof item.id === 'string' && typeof item.title === 'string')
      })
    },
    async getQuests() {
      return load('quests', '/api/game/quests', data => {
        if (!data || data.managed !== true || !Array.isArray(data.quests)) return null
        return data.quests.filter(
          item => item && typeof item.id === 'string' && typeof item.title === 'string'
            && Array.isArray(item.checkpoints) && item.checkpoints.length > 0
            && Array.isArray(item.checkpointOrder),
        )
      })
    },
    getCachedPlaces() {
      if (active && Date.now() - cache.places.at >= ttlMs) {
        void this.getPlaces()
      }
      return cache.places.value
    },
    clearCache() {
      cache.places.at = 0
      cache.places.value = null
      cache.events.at = 0
      cache.events.value = null
      cache.quests.at = 0
      cache.quests.value = null
    },
  }
}

export const djangoCatalog = createDjangoCatalogClient()
