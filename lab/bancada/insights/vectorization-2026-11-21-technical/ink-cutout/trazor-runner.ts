// Copy to the root of the pinned Trazor checkout so workspace imports resolve.
import { readFileSync, writeFileSync } from 'node:fs'
import { normalizeSettings } from '@trazor/core'
import { vectorize } from '@trazor/engine'

const [input, output, width, height, paletteSize] = process.argv.slice(2)
const data = new Uint8ClampedArray(readFileSync(input))
const settings = normalizeSettings({
  mode: 'color', geometry: 'planar', frontEnd: 'ink', layering: 'cutout',
  maxDimension: 0, paletteSize: Number(paletteSize), gradients: false,
})
const result = await vectorize({ width: Number(width), height: Number(height), data }, settings)
writeFileSync(output, result.svg)
console.log(JSON.stringify({ settings, stats: result.stats, warnings: result.warnings }))
