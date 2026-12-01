/* Stockholmsliv: the real-time switch and the derived game clock (real-time stages R2 and R3, docs/REALTIME_SPEC.md).
   enabled(search, storage, dflt): is real time on? dflt when nothing says otherwise (the game passes false: owner 2026-11-26, not the public default until R3).
   `?realtime=1`, or `stockholmsliv-realtime` "1" in localStorage, turns it on only when the developer flag `stockholmsliv-dev` is "1", as for fakeNow;
   without that flag both are ignored. `?realtime=0` or "0" there always turns it off. A missing or unreadable storage gives dflt.
   deriveClock(t0, nowMs): {day, hour} for a life that began at t0: day is the Stockholm calendar day count of the life (day 1 on the
   day it began) and hour the Stockholm time of day as a decimal (14.5 is 14:30), so that with real time on nothing writes the hour.
   fakeNow(search, storage): the milliseconds from a `?fakeclock=<ISO date-time>` address, only when the developer flag
   `stockholmsliv-dev` is "1"; otherwise null, so the live game has no skip.
   Pure: no game state, no DOM. The game reads enabled() and deriveClock() (index.html REALTIME, syncClock); fakeNow is not wired in yet. A classic script; Node can require() it (tests/test_realtime.py). */
(function(root){
'use strict';
const T=typeof module==='object'&&module&&module.exports?require('./stockholm-time.js'):root.StockholmLife['stockholm-time'];
const flag=(storage,k)=>{try{return !!storage&&storage.getItem(k)==='1'}catch(e){return false}};
const stored=(storage,k)=>{try{return storage?storage.getItem(k):null}catch(e){return null}};
const param=(search,k)=>{try{const v=new URLSearchParams(search||'').get(k);return v===null?null:v}catch(e){return null}};
const enabled=(search,storage,dflt)=>{const dev=flag(storage,'stockholmsliv-dev'),p=param(search,'realtime');if(p==='0')return false;if(p==='1'&&dev)return true;const v=stored(storage,'stockholmsliv-realtime');if(v==='0')return false;if(v==='1'&&dev)return true;return !!dflt};
const deriveClock=(t0,nowMs)=>{
  if(!Number.isFinite(t0)||!Number.isFinite(nowMs))throw new RangeError('deriveClock needs two times in milliseconds');
  const p=T.partsAt(nowMs);return{day:T.lifeDay(t0,nowMs),hour:p.hour+p.minute/60+p.second/3600}};
const fakeNow=(search,storage)=>{if(!flag(storage,'stockholmsliv-dev'))return null;const v=param(search,'fakeclock');if(!v)return null;const ms=Date.parse(v);return Number.isFinite(ms)?ms:null};
const api={enabled,deriveClock,fakeNow};
if(typeof module==='object'&&module&&module.exports)module.exports=api;
else (root.StockholmLife=root.StockholmLife||{}).realtime=api;
})(globalThis);
