export interface LiveDjangoPlace {
  id: string
  name: string
  position: [number, number]
  location: string
  category: string
  featuredScore: number
  highlightReason: string
}

export interface DjangoCatalogClient {
  getPlaces(): Promise<LiveDjangoPlace[] | null>
  getEvents(): Promise<Record<string, unknown>[] | null>
  getQuests(): Promise<Record<string, unknown>[] | null>
  getCachedPlaces(): LiveDjangoPlace[] | null
  clearCache(): void
}

export declare function createDjangoCatalogClient(options?: {
  host?: string
  port?: number
  ttlMs?: number
  timeoutMs?: number
  fetchImpl?: (url: string | URL, init?: RequestInit) => Promise<Response>
  enabled?: boolean
}): DjangoCatalogClient

export declare const djangoCatalog: DjangoCatalogClient
