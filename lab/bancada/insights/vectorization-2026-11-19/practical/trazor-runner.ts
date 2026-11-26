// Copy into the pinned Trazor checkout before running so workspace imports resolve.
import { readFileSync, writeFileSync } from 'node:fs'
import { normalizeSettings } from '@trazor/core'
import { vectorize } from '@trazor/engine'

const [input, output, variant] = process.argv.slice(2)
const data = new Uint8ClampedArray(readFileSync(input))
const settings = normalizeSettings(variant === 'trazor-cutout'
  ? { mode: 'color', geometry: 'planar', frontEnd: 'ink', layering: 'cutout', maxDimension: 0 }
  : { maxDimension: 0 })
const result = await vectorize({ width: 128, height: 128, data }, settings)
writeFileSync(output, result.svg)
console.log(JSON.stringify({ settings, stats: result.stats, warnings: result.warnings }))
