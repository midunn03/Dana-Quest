import {destinations,isDestinationsManaged,isStaticDestinationId} from '../data/destinations'
import {quests} from '../data/quests'
import {cityEvents,type CityEvent} from '../data/events'
import {occurrenceFor} from '../../shared/event-policy.mjs'
import type {EventItem} from './events'
import {searchText} from './filters'
export type MapEntry={id:string;title:string;subtitle:string;position:[number,number];href:string;kind:'quest'|'event';start?:number;placeId?:string}
export function mapEntries(mode:'quests'|'events',query:string,now:number,events:CityEvent[]=cityEvents,feed:EventItem[]=[]):MapEntry[]{
 let entries:MapEntry[]
 if(mode==='quests'){
  if(!isDestinationsManaged()){
   entries=quests.map(q=>({id:`quest:${q.id}`,title:q.title,subtitle:q.area,position:q.startPosition,href:`#/quest/${q.id}`,kind:'quest',placeId:q.id}))
  }else{
   const activeById=new Map(destinations.map(place=>[place.id,place]))
   const questIds=new Set<string>()
   entries=[]
   for(const q of quests){
    const livePlace=activeById.get(q.id)
    if(isStaticDestinationId(q.id)&&!livePlace)continue
    questIds.add(q.id)
    entries.push({id:`quest:${q.id}`,title:q.title,subtitle:livePlace?.location||q.area,position:livePlace?.position??q.startPosition,href:`#/quest/${q.id}`,kind:'quest',placeId:q.id})
   }
   for(const place of destinations){
    if(questIds.has(place.id))continue
    entries.push({id:`place:${place.id}`,title:place.name,subtitle:place.location,position:place.position,href:`#/dia-diem/${place.id}`,kind:'quest',placeId:place.id})
   }
  }
 }else{
  const seenEventSlugs=new Set<string>()
  entries=events.flatMap(e=>{
   const occurrence=occurrenceFor(e,now),place=destinations.find(p=>p.id===e.destinationId)
   if(e.status!=='confirmed'||!occurrence||occurrence.end<=now||!place)return []
   seenEventSlugs.add(e.id)
   return [{id:`event:${e.id}`,title:e.title,subtitle:e.location,position:place.position,href:`#/su-kien/${e.id}`,kind:'event' as const,start:occurrence.start,placeId:place.id}]
  }).sort((a,b)=>(a.start??0)-(b.start??0))
  entries.push(...feed.flatMap(event=>{
   if(event.slug&&seenEventSlugs.has(event.slug))return []
   const place=destinations.find(p=>p.id===event.placeId),start=Date.parse(event.start),end=Date.parse(event.end)
   if(!place||!Number.isFinite(start)||!Number.isFinite(end)||end<=now)return []
   return [{id:`django:${event.id}:${event.start}`,title:event.title,subtitle:event.placeName,position:place.position,href:event.slug?`#/su-kien/${event.slug}`:`#/dia-diem/${place.id}`,kind:'event' as const,start,placeId:place.id}]
  }))
 }
 entries.sort((a,b)=>(a.start??0)-(b.start??0))
 const search=searchText(query)
 return entries.filter(e=>!search||searchText(`${e.title} ${e.subtitle} ${e.id} ${destinations.find(p=>p.id===e.placeId)?.name??''}`).includes(search))
}
