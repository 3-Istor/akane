import { describe, expect, it } from 'vitest'
import { ApiError } from '../api.js'
import { setLanguage } from '../i18n/index.js'
import { errorMessage, offlineReview, sessionExpired } from './errors.js'

describe('errorMessage', () => {
  it('says the connection is missing when offline', () => {
    expect(errorMessage(new ApiError(0, 'hors ligne'))).toBe("Pas de connexion. Réessaie dans un moment.")
  })

  it('uses the given offline text when there is one', () => {
    expect(errorMessage(new ApiError(0, 'hors ligne'), offlineReview())).toBe(
      "Pas de connexion, ta réponse n'est pas enregistrée",
    )
  })

  it('asks to reload on 401', () => {
    expect(errorMessage(new ApiError(401, 'Unauthorized'))).toBe(sessionExpired())
    expect(sessionExpired()).toBe('Connexion expirée, recharge la page')
  })

  it('stays calm and generic otherwise', () => {
    expect(errorMessage(new ApiError(500, 'boom'))).toBe('Un souci du côté du serveur. Réessaie dans un moment.')
    expect(errorMessage(new Error('x'))).toBe('Un souci du côté du serveur. Réessaie dans un moment.')
  })

  it('speaks English when the app does', () => {
    setLanguage('en')
    expect(errorMessage(new ApiError(0, 'offline'))).toBe('No connection. Try again in a moment.')
    expect(errorMessage(new ApiError(401, 'x'))).toBe('Your login expired, reload the page')
  })
})
