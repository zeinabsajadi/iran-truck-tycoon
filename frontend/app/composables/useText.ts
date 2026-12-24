import { defaultLocale, locales, type Messages } from '~/locales'

export function useText(): Messages {
  return locales[defaultLocale].messages
}
