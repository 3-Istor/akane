import { t } from '../i18n/index.js'

// Messages in the current language, read when needed (the language can change at any time).
export const offline = () => t('errors.offline')
export const offlineReview = () => t('errors.offlineReview')
export const sessionExpired = () => t('errors.sessionExpired')
export const generic = () => t('errors.generic')

// Short message for an ApiError (status 0 = offline).
export function errorMessage(error, offlineText = offline()) {
  const status = error?.status
  if (status === 0) return offlineText
  if (status === 401) return sessionExpired()
  return generic()
}
