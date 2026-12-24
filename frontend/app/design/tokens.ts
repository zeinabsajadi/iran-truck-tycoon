// Single source for design tokens. Tailwind and the contrast tests both read this file.
export const colors = {
  asphalt: '#23303A',
  concrete: '#E6E4DE',
  paper: '#F8F8F5',
  ink: '#14191F',
  muted: '#48535E',
  line: '#C4C1B8',
  tile: '#0F7C80',
  'tile-deep': '#0A5E61',
  amber: '#E8A317',
  brick: '#A4472F',
  white: '#FFFFFF',
} as const

export type ColorToken = keyof typeof colors

/** Text and background pairs the UI is allowed to use. Each is tested against WCAG AA. */
export const textPairs: ReadonlyArray<readonly [ColorToken, ColorToken]> = [
  ['ink', 'concrete'],
  ['ink', 'paper'],
  ['muted', 'concrete'],
  ['muted', 'paper'],
  ['white', 'asphalt'],
  ['amber', 'asphalt'],
  ['white', 'tile'],
  ['white', 'tile-deep'],
  ['white', 'brick'],
  ['brick', 'paper'],
  ['ink', 'amber'],
]

export const fontFamily = {
  body: ['Vazirmatn', 'Tahoma', 'sans-serif'],
  display: ['Lalezar', 'Vazirmatn', 'Tahoma', 'sans-serif'],
}

export const fontSize = {
  caption: ['0.8125rem', { lineHeight: '1.6' }],
  body: ['1rem', { lineHeight: '1.8' }],
  heading: ['1.375rem', { lineHeight: '1.6' }],
  title: ['1.875rem', { lineHeight: '1.5' }],
} as const

export const borderRadius = { field: '0.25rem', panel: '0.625rem', pill: '999px' } as const
