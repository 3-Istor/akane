export const DAY_INITIALS = ['L', 'M', 'M', 'J', 'V', 'S', 'D']
export const DAY_NAMES = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']

// 0 = Monday ... 6 = Sunday
export function weekdayIndex(date = new Date()) {
  return (date.getDay() + 6) % 7
}
