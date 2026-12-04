import type { IncomingMessage, ServerResponse } from 'node:http'
import type { DjangoCatalogClient } from './django-catalog.mjs'
type Middleware = (request: IncomingMessage, response: ServerResponse, next: () => void) => void
export declare function createAuthApi(options?: {
  file?: string
  eventClock?: () => number
  presentationEnabled?: boolean
  trustProxy?: boolean
  djangoCatalog?: DjangoCatalogClient
}): Middleware
export declare function normalizePhone(value: unknown): string
export declare const authApi: Middleware
