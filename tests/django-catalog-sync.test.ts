// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest'
import { destinations, getActiveDestination, isDestinationsManaged } from '../src/data/destinations'
import { _resetPlaceCatalogForTests, applyPlaceCatalogPayload } from '../src/lib/placeContent'
import { mapEntries } from '../src/lib/mapEntries'
import { publishedExperienceCount } from '../src/lib/questPresentation'
import { parseEventCatalog, resolveEventImage } from '../src/data/events'
import { occurrenceFor } from '../shared/event-policy.mjs'
import { _resetQuestCatalogForTests, applyQuestCatalogPayload, getQuest, isQuestsManaged, quests } from '../src/data/quests'

afterEach(() => {
  _resetPlaceCatalogForTests()
  _resetQuestCatalogForTests()
})

describe('Django managed places & events frontend integration', () => {
  it('adds new Django places and hides disabled places on map, catalog and counts', () => {
    expect(isDestinationsManaged()).toBe(false)
    expect(destinations.length).toBe(15)

    applyPlaceCatalogPayload({
      managed: true,
      places: [
        {
          id: 'cau-rong',
          name: 'Cầu Rồng (đã cập nhật)',
          lat: 16.0611,
          lng: 108.2277,
          category: 'landmark',
          area: 'Hải Châu, Đà Nẵng',
          description: 'Mô tả từ Django Admin',
          photos: [{ url: '/media/place-photos/cau-rong.png', caption: 'Cầu Rồng', credit: 'Admin' }],
        },
        {
          id: 'mi-quang-moi',
          name: 'Mì Quảng Đà Nẵng (Mới)',
          lat: 16.068,
          lng: 108.221,
          category: 'food',
          area: 'Hải Châu, Đà Nẵng',
          highlight: 'Đặc sản địa phương',
          description: 'Quán thêm trực tiếp từ Django Admin',
          photos: [],
        },
      ],
      items: {},
    })

    expect(isDestinationsManaged()).toBe(true)
    expect(destinations.map(p => p.id)).toEqual(['cau-rong', 'mi-quang-moi'])
    expect(getActiveDestination('mi-quang-moi')?.category).toBe('food')
    expect(getActiveDestination('bai-bien-nam-o')).toBeUndefined()

    const questEntries = mapEntries('quests', '', Date.now(), [])
    const entryIds = questEntries.map(e => e.id)
    expect(entryIds).toContain('quest:due-dau-an-50-nam')
    expect(entryIds).toContain('quest:cau-rong')
    expect(entryIds).toContain('place:mi-quang-moi')
    expect(entryIds).not.toContain('quest:bai-bien-nam-o')
    expect(publishedExperienceCount()).toBe(3)
  })

  it('parses Django event catalog and computes recurring occurrences identically to dragon-weekend', () => {
    const parsed = parseEventCatalog({
      managed: true,
      items: [
        {
          id: 'cau-rong-phun-lua',
          title: 'Cầu Rồng phun lửa',
          summary: 'Biểu diễn cuối tuần',
          location: 'Cầu Rồng, Đà Nẵng',
          scheduleLabel: '21:00 T6-T7-CN',
          destinationId: 'cau-rong',
          status: 'confirmed',
          category: 'Biểu diễn',
          area: 'Sông Hàn',
          price: 'Miễn phí',
          image: 'cau-rong',
          imageUrl: '/media/events/cau-rong.jpg',
          sourceUrl: 'https://danangfantasticity.com/',
          tips: 'Đến sớm',
          recurrence: { weekdays: [0, 5, 6], startMinutes: 21 * 60, endMinutes: 21 * 60 + 20 },
        },
        {
          id: 'bad-url-event',
          title: 'Sự kiện mới không ảnh',
          status: 'confirmed',
          imageUrl: 'javascript:alert(1)',
          sourceUrl: 'javascript:alert(1)',
          startAt: '2026-12-10T18:00:00+07:00',
          endAt: '2026-12-10T20:00:00+07:00',
        },
      ],
    })

    expect(parsed.managed).toBe(true)
    expect(parsed.items).toHaveLength(2)
    expect(resolveEventImage(parsed.items[0])).toBe('/media/events/cau-rong.jpg')
    expect(resolveEventImage(parsed.items[1])).toBe('')
    expect(parsed.items[1].sourceUrl).toBe('')

    const refNow = Date.parse('2026-10-21T10:00:00+07:00')
    const occFromRecurrence = occurrenceFor(parsed.items[0], refNow)
    const occFromLegacy = occurrenceFor(
      { id: 'cau-rong-phun-lua', status: 'confirmed', recurring: 'dragon-weekend' },
      refNow,
    )
    expect(occFromRecurrence).toEqual(occFromLegacy)
  })

  it('deduplicates Django catalog events against feed items on the map', () => {
    const now = Date.parse('2026-12-04T12:00:00+07:00')
    const catalog = [
      {
        id: 'cau-rong-phun-lua',
        title: 'Cầu Rồng phun lửa',
        location: 'Cầu Rồng',
        destinationId: 'cau-rong',
        status: 'confirmed' as const,
        startAt: '2026-12-04T21:00:00+07:00',
        endAt: '2026-12-04T21:20:00+07:00',
      },
    ]
    const feed = [
      {
        id: 1,
        slug: 'cau-rong-phun-lua',
        title: 'Cầu Rồng phun lửa',
        placeId: 'cau-rong',
        placeName: 'Cầu Rồng',
        start: '2026-12-04T21:00:00+07:00',
        end: '2026-12-04T21:20:00+07:00',
        status: 'later' as const,
      },
    ]
    const entries = mapEntries('events', '', now, catalog as never, feed as never)
    expect(entries).toHaveLength(1)
    expect(entries[0].id).toBe('event:cau-rong-phun-lua')
  })

  it('overrides quest questions and answers live when Django manages quests', () => {
    expect(isQuestsManaged()).toBe(false)
    expect(quests.length).toBe(16)

    applyQuestCatalogPayload({
      managed: true,
      quests: [
        {
          id: 'quest-moi-admin',
          title: 'Hành trình mới từ Django Admin',
          summary: 'Cốt truyện tạo ngay trên Admin',
          city: 'Đà Nẵng',
          area: 'Hải Châu',
          startPosition: [16.068, 108.221],
          estimatedMinutes: 10,
          safetyNote: 'Đi bộ an toàn',
          checkpointOrder: ['cau-hoi-1'],
          checkpoints: [
            {
              id: 'cau-hoi-1',
              title: 'Câu hỏi mở màn',
              story: 'Câu chuyện mẫu',
              instruction: 'Nhập đáp án',
              placeLabel: 'Hải Châu',
              challenge: { type: 'text', prompt: 'Đặc sản nổi tiếng?', acceptedAnswers: ['Mì Quảng'] },
              reward: { xp: 40, coins: 15 },
              sourceUrls: [],
              hint: 'Món sợi vàng',
            },
          ],
        },
      ],
    })

    expect(isQuestsManaged()).toBe(true)
    expect(quests.length).toBe(1)
    const live = getQuest('quest-moi-admin')
    expect(live?.title).toBe('Hành trình mới từ Django Admin')
    expect(live?.checkpoints[0].challenge.type).toBe('text')
    if (live?.checkpoints[0].challenge.type === 'text') {
      expect(live.checkpoints[0].challenge.acceptedAnswers).toEqual(['Mì Quảng'])
    }
  })
})
