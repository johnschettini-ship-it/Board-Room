// Writes the six crew sprites (13x20 RGBA, as the office draws them) to
// figures/out/crew.json for make_figures.py. Run from the repository root:
//   npx tsx figures/dump-sprites.ts
import { mkdirSync, writeFileSync } from 'node:fs'
import { createOffice } from '../hooks/world.ts'

const o = createOffice({ theme: 'night', motion: 'reduced', zoom: 1 })
const out: Record<string, { name: string; px: number[] }> = {}
for (const c of o.crew()) out[c.id] = { name: c.name, px: Array.from(o.crewSprite(c.id).data) }
mkdirSync('figures/out', { recursive: true })
writeFileSync('figures/out/crew.json', JSON.stringify(out))
console.log(`wrote figures/out/crew.json: ${Object.values(out).map(v => v.name).join(', ')}`)
