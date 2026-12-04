export const MINUTE=60000
const VN_OFFSET_MS=7*3600000
const VN_OFFSET_MINUTES=7*60
export function dueNotice(state={},start,now){
 if(!Number.isFinite(start)||!Number.isFinite(now)||now>=start)return null
 if(state.choice==='attend')return now>=start-30*MINUTE&&!state.remindedAt?'reminder':null
 if(state.choice==='removed'||now<start-180*MINUTE||now>=start-30*MINUTE)return null
 return now>=(state.nextAt||0)?'invite':null
}
export function decideEvent(state={},choice,now){
 if(choice==='attend')return {...state,choice,nextAt:0,updatedAt:now}
 if(choice==='remove')return {...state,choice:'removed',nextAt:0,updatedAt:now}
 return {...state,choice:'later',nextAt:now+60*MINUTE,updatedAt:now}
}
export function claimNotice(state={},kind,now){return kind==='reminder'?{...state,remindedAt:now,updatedAt:now}:{...state,nextAt:now+60*MINUTE,updatedAt:now}}
function recurringOccurrence(rule,now){
 if(!rule||typeof rule!=='object')return null
 const weekdays=Array.isArray(rule.weekdays)?rule.weekdays.filter(d=>Number.isInteger(d)&&d>=0&&d<=6):[]
 const allDay=rule.allDay===true
 const startMinutes=Number.isFinite(rule.startMinutes)?rule.startMinutes:0
 const endMinutes=Number.isFinite(rule.endMinutes)?rule.endMinutes:1439
 const startDate=typeof rule.startDate==='string'?rule.startDate:''
 const endDate=typeof rule.endDate==='string'?rule.endDate:''
 const local=new Date(now+VN_OFFSET_MS)
 for(let offset=-1;offset<=60;offset++){
  const day=new Date(Date.UTC(local.getUTCFullYear(),local.getUTCMonth(),local.getUTCDate()+offset))
  const isoDay=day.toISOString().slice(0,10)
  if(startDate&&isoDay<startDate)continue
  if(endDate&&isoDay>endDate)break
  if(weekdays.length&&!weekdays.includes(day.getUTCDay()))continue
  let start,end
  if(allDay){
   start=day.getTime()-VN_OFFSET_MS
   end=start+86400000-1000
  }else{
   start=day.getTime()+(startMinutes-VN_OFFSET_MINUTES)*MINUTE
   const duration=endMinutes>startMinutes?(endMinutes-startMinutes):(1440-startMinutes+endMinutes)
   end=start+duration*MINUTE
  }
  if(end>now)return {start,end}
 }
 return null
}
export function occurrenceFor(event,now=Date.now()){
 if(event.status==='cancelled')return null
 let start=Date.parse(event.startAt||''),end=Date.parse(event.endAt||'')
 if(event.recurring==='dragon-weekend'){
  const local=new Date(now+VN_OFFSET_MS)
  for(let offset=0;offset<8;offset++){
   const day=new Date(Date.UTC(local.getUTCFullYear(),local.getUTCMonth(),local.getUTCDate()+offset))
   const candidate=day.getTime()+14*3600000
   if([0,5,6].includes(day.getUTCDay())&&candidate+20*MINUTE>now){start=candidate;end=start+20*MINUTE;break}
  }
 }else if(event.recurrence&&(!Number.isFinite(start)||!Number.isFinite(end)||end<=now)){
  const next=recurringOccurrence(event.recurrence,now)
  if(next){start=next.start;end=next.end}
 }
 if(!Number.isFinite(start)||!Number.isFinite(end)||end<=now||end<=start)return null
 return {key:`${event.id}:${start}`,start,end}
}
