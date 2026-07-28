const INDIA_DATE_TIME_OPTIONS = {
  timeZone: 'Asia/Kolkata',
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hour12: false,
}

export function formatIndianDateTime(value) {
  let date

  if (value instanceof Date) {
    date = value
  } else if (typeof value === 'string') {
    const isoLikeValue = value.trim().replace(' ', 'T')
    const hasTimezone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(isoLikeValue)

    // SQLite serializes the backend's UTC-aware datetimes without their offset.
    // Restore UTC only for those offset-less API timestamp strings.
    date = new Date(hasTimezone ? isoLikeValue : `${isoLikeValue}Z`)
  } else {
    date = new Date(value)
  }

  if (Number.isNaN(date.getTime())) {
    return 'Unavailable'
  }

  return `${date.toLocaleString('en-IN', INDIA_DATE_TIME_OPTIONS)} IST`
}
