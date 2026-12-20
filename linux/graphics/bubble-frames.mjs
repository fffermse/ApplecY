// Bubble's original vector animation. Rebuild with Node and Inkscape.
import {execFileSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
const base=fileURLToPath(new URL('../iso/includes.chroot/usr/share/applecy/',import.meta.url))
const frames=['idle','blink','asleep','sleep-drift','wake','think-a','think-b','think-c','talk-blink','talk-open','talk-small','talk-lilac','talk-mint','talk-sun','sad','sad-open','sad-small']
for(const frame of frames){
  const closed=/blink|sleep/.test(frame), sad=frame.startsWith('sad')
  const thinking=frame.startsWith('think')
  const shift=thinking?{'think-a':-4,'think-b':0,'think-c':4}[frame]:0
  const rim=({'talk-mint':'#42ffd2','talk-sun':'#ffce69','talk-lilac':'#c6acff'})[frame]||'#5ff6ff'
  const eyes=[-1,1].map(s=>`<g transform="translate(${88+31*s} 88)">
  <ellipse cx="${s*10}" cy="18" rx="12" ry="6" fill="#ff86ad" opacity=".8"/>
  ${closed?'<path d="M-11 0 Q0 13 11 0" fill="none" stroke="#103765" stroke-width="5" stroke-linecap="round"/>':
  `<g transform="translate(${shift} ${thinking?-5:0})"><ellipse rx="12" ry="16" fill="url(#eye)" stroke="#123665" stroke-width="2"/>
   <circle cx="-4" cy="-6" r="5" fill="white"/><circle cx="4" cy="5" r="2.4" fill="white"/></g>`}
  ${sad?`<path d="M${s*10} -22 q${-s*8} 1 ${-s*16} -5" fill="none" stroke="#31587b" stroke-width="3" stroke-linecap="round"/>`:''}</g>`).join('')
  let mouth='<path d="M72 108 Q88 128 104 108" stroke="#17395e" stroke-width="5" stroke-linecap="round" fill="none"/>'
  if(sad)mouth='<path d="M76 117 Q88 105 100 117" stroke="#17395e" stroke-width="4" stroke-linecap="round" fill="none"/>'
  if(thinking||closed||frame.endsWith('small')||frame==='sad-open')mouth=`<ellipse cx="88" cy="112" rx="${thinking?5:8}" ry="${frame==='sad-open'?9:5}" fill="#18375c"/>`
  else if(frame.startsWith('talk')||frame==='wake') mouth='<path d="M70 106 Q88 110 106 106 C103 134 73 134 70 106" fill="#193659"/><path d="M76 120 Q88 110 100 120 Q88 134 76 120" fill="#ff827e"/>'
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="176" height="176" viewBox="0 0 176 176">
  <defs><radialGradient id="glass" cx=".46" cy=".41" r=".59">
  <stop stop-color="#f0ffff"/><stop offset=".46" stop-color="#78f8ff"/><stop offset=".72" stop-color="#1ac7f3"/>
  <stop offset=".84" stop-color="#1274cb"/><stop offset=".94" stop-color="${rim}"/><stop offset="1" stop-color="#3774bb"/></radialGradient>
  <linearGradient id="eye" x2="0" y2="1"><stop stop-color="#091a48"/><stop offset=".66" stop-color="#14346a"/><stop offset="1" stop-color="#528df4"/></linearGradient>
  <linearGradient id="shine" x2="0" y2="1"><stop stop-color="white"/><stop offset="1" stop-color="white" stop-opacity=".04"/></linearGradient></defs>
  <g transform="rotate(${frame==='sleep-drift'?-9:shift} 88 88)">
  <circle cx="88" cy="88" r="83" fill="url(#glass)" stroke="#a5faff" stroke-width="2"/>
  <path d="M21 71 C26 4 131 -11 151 62 Q118 32 21 71" fill="url(#shine)"/>
  <path d="M32 126 Q70 169 143 122 Q95 192 32 126" fill="url(#shine)" opacity=".8"/>
  <ellipse cx="53" cy="32" rx="19" ry="7" transform="rotate(-29 53 32)" fill="white"/>
  <circle cx="29" cy="51" r="5" fill="white"/>
  <path d="M151 64 q9 19 1 36" stroke="#e8ffff" stroke-width="5" stroke-linecap="round" opacity=".6" fill="none"/>
  ${eyes}${mouth}</g></svg>`
  const draw=(name,size)=>execFileSync('inkscape',['--pipe','--export-type=png','--export-width='+size,'--export-filename='+base+name+'.png'],{input:svg})
  draw('mascot/'+frame,176)
  if(frame==='idle')draw('icons/bubble',352)
}
