import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

import { assets, maxAssetBytes } from '~/config/assets.config'
import { colors, textPairs } from '~/design/tokens'
import { defaultLocale, locales } from '~/locales'
import { formatToman } from '~/utils/format'

function luminance(hex: string): number {
  const [r = 0, g = 0, b = 0] = [1, 3, 5].map((start) => {
    const channel = parseInt(hex.slice(start, start + 2), 16) / 255
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function sources(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name)
    return entry.isDirectory() ? sources(path) : [path]
  })
}

const componentFiles = sources('app').filter((file) => file.endsWith('.vue'))

describe('design system', () => {
  it.each(textPairs)('%s on %s meets WCAG AA for normal text', (text, background) => {
    const [dark = 0, light = 0] = [luminance(colors[text]), luminance(colors[background])].sort(
      (a, b) => a - b,
    )
    expect((light + 0.05) / (dark + 0.05)).toBeGreaterThanOrEqual(4.5)
  })

  it.each(componentFiles)('%s uses only logical (RTL-safe) utilities', (file) => {
    const physical =
      /(?<![\w-])-?(?:[mp][lr]|left|right|border-[lr]|rounded-[lr])-|text-(?:left|right)/
    expect(readFileSync(file, 'utf8')).not.toMatch(physical)
  })

  it.each(componentFiles)('%s contains no artwork path or hardcoded Persian text', (file) => {
    const source = readFileSync(file, 'utf8')
    expect(source).not.toContain('assets/art')
    expect(source).not.toMatch(/\.(webp|avif|png|jpe?g|svg)['"`]/)
    expect(source).not.toMatch(/[\u0600-\u06FF]/)
  })

  it.each(Object.entries(assets))('asset %s exists and is within budget', (_key, asset) => {
    const file = join('public', asset.path)
    expect(existsSync(file)).toBe(true)
    expect(statSync(file).size).toBeLessThanOrEqual(maxAssetBytes)
  })

  it('defaults to right-to-left Persian', () => {
    expect(locales[defaultLocale].dir).toBe('rtl')
  })

  it('formats money with Persian digits and refuses fractions', () => {
    expect(formatToman(1500000)).toBe('۱٬۵۰۰٬۰۰۰ تومان')
    expect(() => formatToman(1.5)).toThrow(RangeError)
  })
})
