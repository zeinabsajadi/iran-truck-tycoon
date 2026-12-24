import type { Config } from 'tailwindcss'

import { borderRadius, colors, fontFamily, fontSize } from './app/design/tokens'

export default {
  content: ['./app/**/*.{vue,ts}'],
  theme: {
    // Colours and type replace Tailwind's defaults so only design tokens can be used.
    colors: { transparent: 'transparent', current: 'currentColor', ...colors },
    fontFamily,
    fontSize: Object.fromEntries(
      Object.entries(fontSize).map(([name, [size, options]]) => [
        name,
        [size, { ...options }] as [string, { lineHeight: string }],
      ]),
    ),
    extend: { borderRadius },
  },
} satisfies Config
