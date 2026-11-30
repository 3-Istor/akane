export const OFFLINE = 'Pas de connexion. Réessaie dans un moment.'
export const OFFLINE_REVIEW = "Pas de connexion, ta réponse n'est pas enregistrée"
export const SESSION_EXPIRED = 'Connexion expirée, recharge la page'
export const GENERIC = 'Un souci du côté du serveur. Réessaie dans un moment.'

// Short French message for an ApiError (status 0 = offline).
export function errorMessage(error, offlineText = OFFLINE) {
  const status = error?.status
  if (status === 0) return offlineText
  if (status === 401) return SESSION_EXPIRED
  return GENERIC
}
