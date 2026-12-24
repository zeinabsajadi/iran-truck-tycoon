import { defaultLocale, locales } from '~/locales'

const locale = locales[defaultLocale]
const numberFormat = new Intl.NumberFormat(locale.intl)

export function formatNumber(value: number): string {
  return numberFormat.format(value)
}

/** Display only. Money arrives from the server as whole Toman; the client never computes it. */
export function formatToman(amount: number): string {
  if (!Number.isSafeInteger(amount)) {
    throw new RangeError('Toman amounts must be safe integers.')
  }
  return `${numberFormat.format(amount)} ${locale.messages.currency}`
}
