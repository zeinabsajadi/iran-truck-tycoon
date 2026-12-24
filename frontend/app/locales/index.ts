import fa from './fa'

export type Messages = typeof fa

/** Add a language by adding a file of type `Messages` and one entry here. */
export const locales = {
  fa: { dir: 'rtl', intl: 'fa-IR', messages: fa },
} as const satisfies Record<string, { dir: 'rtl' | 'ltr'; intl: string; messages: Messages }>

export type LocaleCode = keyof typeof locales

export const defaultLocale: LocaleCode = 'fa'
