import { readFileSync, writeFileSync } from 'node:fs'
import { normalizeSettings } from '@trazor/core'
import { ink } from '@trazor/raster'
import { vectorize } from '@trazor/engine'
import { cleanLabels, edgeNoise, intakeIsSoft } from './packages/engine/src/ink.ts'

const [input, output] = process.argv.slice(2)
const data = new Uint8ClampedArray(readFileSync(input))
const image = { width: 128, height: 128, data }
const clean = cleanLabels(image)
const residual = ink.boundaryResidual(clean.rgb, clean.labels, 128, 128, clean.palette.inkRgb)
const stages: unknown[] = []
const settings = normalizeSettings({ geometry: 'planar', frontEnd: 'ink', layering: 'cutout', maxDimension: 0 })
const result = await vectorize(image, settings, undefined, {
  onPlanarStage(stage, map, fits) {
    stages.push({ stage, faces: map.faces.label.length, edges: map.edges.length,
      points: map.edges.reduce((n, e) => n + e.points.length / 2, 0),
      fittedEdges: fits?.length })
  },
})
writeFileSync(output, result.svg)
console.log(JSON.stringify({
  intakeIsSoft: intakeIsSoft(image), edgeNoise: edgeNoise(image, clean),
  boundaryResidualLevels: residual.level * 255, boundarySamples: residual.samples,
  cleanInks: clean.palette.inkRgb.length / 3, stages, stats: result.stats,
}))
