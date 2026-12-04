import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, it, vi } from 'vitest'
import { createEventsFeedProxy } from '../server/events-feed-proxy.mjs'
import { createDjangoCatalogClient } from '../server/django-catalog.mjs'
import { applyGameAction, readGameState } from '../server/game-logic.mjs'
import { createAuthApi } from '../server/auth.mjs'

describe('Django managed places & events Node server integration', () => {
  it('proxies /api/events/catalog through eventsFeedProxy', async () => {
    const fetchImpl = vi.fn(async () => new Response('{"managed":true,"items":[]}', {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    }))
    const proxy = createEventsFeedProxy({ host: '127.0.0.1', port: 8000, fetchImpl })
    let body = ''
    const res = {
      statusCode: 0,
      setHeader() {},
      end(value = '') { body = String(value) },
    }
    await proxy({ url: '/api/events/catalog', method: 'GET' } as never, res as never, () => {
      throw new Error('Catalog request must not fall through')
    })
    expect(res.statusCode).toBe(200)
    expect(JSON.parse(body)).toEqual({ managed: true, items: [] })
  })

  it('accepts Django-added places in Node game-logic and Django-added events in Node auth event-state', async () => {
    const extra = new Map<string, [number, number]>([['mi-quang-moi', [16.068, 108.221]]])
    const assigned = applyGameAction(
      { version: 1, destinations: {}, redemptions: [] },
      { type: 'assign', destinationId: 'mi-quang-moi', count: 5 },
      [],
      extra,
    )
    expect(assigned.destinations['mi-quang-moi'].selected).toHaveLength(5)
    expect(readGameState(assigned, extra).destinations['mi-quang-moi'].started).toBe(true)

    const dir = mkdtempSync(join(tmpdir(), 'dana-django-sync-'))
    try {
      const mockCatalog = createDjangoCatalogClient({
        enabled: true,
        fetchImpl: async (url: string | URL) => {
          const href = String(url)
          if (href.endsWith('/api/pixel/places')) {
            return new Response(JSON.stringify({
              managed: true,
              places: [{ id: 'mi-quang-moi', name: 'Mì Quảng Mới', lat: 16.068, lng: 108.221 }],
            }), { status: 200 })
          }
          if (href.endsWith('/api/game/quests')) {
            return new Response(JSON.stringify({
              managed: true,
              quests: [{
                id: 'quest-moi-admin',
                title: 'Quest tạo từ Django Admin',
                summary: 'Thử nghiệm chấm điểm',
                city: 'Đà Nẵng',
                area: 'Hải Châu',
                startPosition: [16.068, 108.221],
                estimatedMinutes: 10,
                safetyNote: '',
                checkpointOrder: ['cp-1'],
                checkpoints: [{
                  id: 'cp-1',
                  title: 'Câu 1',
                  story: '',
                  instruction: '',
                  placeLabel: 'Hải Châu',
                  challenge: { type: 'text', prompt: 'Món ăn?', acceptedAnswers: ['Mì Quảng'] },
                  reward: { xp: 30, coins: 25 },
                  sourceUrls: [],
                }],
              }],
            }), { status: 200 })
          }
          return new Response(JSON.stringify({
            managed: true,
            items: [{
              id: 'le-hoi-moi-admin',
              title: 'Lễ hội thêm từ Django Admin',
              status: 'confirmed',
              startAt: '2026-12-10T18:00:00+07:00',
              endAt: '2026-12-10T21:00:00+07:00',
            }],
          }), { status: 200 })
        },
      })
      const now = Date.parse('2026-12-10T12:00:00+07:00')
      const api = createAuthApi({
        file: join(dir, 'accounts.json'),
        eventClock: () => now,
        djangoCatalog: mockCatalog,
      })

      async function req(method: string, path: string, body?: unknown, headers: Record<string, string> = {}) {
        const payload = body === undefined ? '' : JSON.stringify(body)
        const chunks = payload ? [Buffer.from(payload)] : []
        const request = {
          method,
          url: path,
          headers: { ...(payload ? { 'content-type': 'application/json' } : {}), ...headers },
          socket: { remoteAddress: '127.0.0.1' },
          async *[Symbol.asyncIterator]() { for (const c of chunks) yield c },
        }
        let status = 200
        let raw = ''
        const resHeaders: Record<string, string | string[]> = {}
        const response = {
          get statusCode() { return status },
          set statusCode(v: number) { status = v },
          setHeader(k: string, v: string | string[]) { resHeaders[k.toLowerCase()] = v },
          end(v = '') { raw = String(v) },
        }
        await new Promise<void>(resolve => {
          const origEnd = response.end
          response.end = (v = '') => { origEnd(v); resolve() }
          api(request as never, response as never, () => resolve())
        })
        return { status, data: raw ? JSON.parse(raw) : null, headers: resHeaders }
      }

      const reg = await req('POST', '/api/auth/register', { name: 'adminsync', password: 'password123' })
      expect(reg.status).toBe(200)
      const cookie = String(reg.headers['set-cookie']).split(';')[0]
      const userId = reg.data.user.id

      const assignRes = await req('POST', '/api/auth/game', {
        kind: 'action',
        revision: 0,
        action: { type: 'assign', destinationId: 'mi-quang-moi', count: 5 },
      }, { cookie, 'x-dana-user': userId })
      expect(assignRes.status).toBe(200)
      expect(assignRes.data.state.destinations['mi-quang-moi'].selected).toHaveLength(5)

      const evState = await req('GET', '/api/auth/event-state', undefined, { cookie, 'x-dana-user': userId })
      expect(evState.status).toBe(200)
      expect(evState.data.catalog.map((e: { id: string }) => e.id)).toEqual(['le-hoi-moi-admin'])

      const startMs = Date.parse('2026-12-10T18:00:00+07:00')
      const attend = await req('POST', '/api/auth/event-state', {
        eventId: 'le-hoi-moi-admin',
        key: `le-hoi-moi-admin:${startMs}`,
        action: 'attend',
      }, { cookie, 'x-dana-user': userId })
      expect(attend.status).toBe(200)
      expect(attend.data.events.decisions[`le-hoi-moi-admin:${startMs}`].choice).toBe('attend')

      // Grade a brand-new Quest defined only in Django Admin and verify wallet credits its coins
      const qHeaders = { cookie, 'x-dana-user': userId }
      expect((await req('POST', '/api/auth/quest-runs', { type: 'start', questId: 'quest-moi-admin' }, qHeaders)).status).toBe(200)
      expect((await req('POST', '/api/auth/quest-runs', { type: 'confirm-arrival', questId: 'quest-moi-admin' }, qHeaders)).status).toBe(200)
      expect((await req('POST', '/api/auth/quest-runs', { type: 'continue-story', questId: 'quest-moi-admin' }, qHeaders)).status).toBe(200)
      const wrong = await req('POST', '/api/auth/quest-runs', { type: 'complete-checkpoint', questId: 'quest-moi-admin', checkpointId: 'cp-1', answer: 'Sai rồi' }, qHeaders)
      expect(wrong.status).toBe(400)
      const right = await req('POST', '/api/auth/quest-runs', { type: 'complete-checkpoint', questId: 'quest-moi-admin', checkpointId: 'cp-1', answer: 'mi quang' }, qHeaders)
      expect(right.status).toBe(200)
      expect(right.data.quests['quest-moi-admin'].completedCheckpointIds).toEqual(['cp-1'])
      const walletRes = await req('GET', '/api/auth/wallet', undefined, qHeaders)
      expect(walletRes.status).toBe(200)
      expect(walletRes.data.balance).toBe(25)
    } finally {
      rmSync(dir, { recursive: true, force: true })
    }
  })
})
