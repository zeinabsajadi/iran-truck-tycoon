import type { IconName } from '~/components/ui/icons'
import type { Messages } from '~/locales'

export interface NavigationItem {
  to: string
  icon: IconName
  label: Exclude<keyof Messages['nav'], 'label'>
}

export const navigation: readonly NavigationItem[] = [
  { to: '/home', icon: 'home', label: 'home' },
  { to: '/market', icon: 'market', label: 'market' },
  { to: '/garage', icon: 'garage', label: 'garage' },
  { to: '/map', icon: 'map', label: 'map' },
  { to: '/more', icon: 'more', label: 'more' },
]
