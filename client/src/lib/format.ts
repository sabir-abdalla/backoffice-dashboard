const yen = new Map<string, Intl.NumberFormat>()

function yenFormatter(locale: string): Intl.NumberFormat {
  const key = locale
  let formatter = yen.get(key)
  if (!formatter) {
    formatter = new Intl.NumberFormat(locale, {
      style: 'currency',
      currency: 'JPY',
      maximumFractionDigits: 0
    })
    yen.set(key, formatter)
  }
  return formatter
}

export function formatYen(value: number, locale: string): string {
  return yenFormatter(locale).format(value)
}

/** Compact axis labels: ¥1.2M in English, ¥120万 in Japanese. */
export function formatCompactYen(value: number, locale: string): string {
  const absolute = Math.abs(value)
  if (locale === 'ja') {
    if (absolute >= 100_000_000) return `¥${(value / 100_000_000).toFixed(1)}億`
    if (absolute >= 10_000) return `¥${Math.round(value / 10_000)}万`
    return `¥${value}`
  }
  if (absolute >= 1_000_000) return `¥${(value / 1_000_000).toFixed(1)}M`
  if (absolute >= 1_000) return `¥${(value / 1_000).toFixed(0)}K`
  return `¥${value}`
}

/** Parse a YYYY-MM-DD string as a local date and format it for the locale. */
export function formatDate(isoDate: string, locale: string): string {
  const [year, month, day] = isoDate.split('-').map(Number)
  if (!year || !month || !day) return isoDate
  return new Intl.DateTimeFormat(locale, { dateStyle: 'medium' }).format(
    new Date(year, month - 1, day)
  )
}
