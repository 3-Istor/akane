import { describe, expect, it } from 'vitest'
import { ApiError } from '../api.js'
import { errorMessage, OFFLINE_REVIEW, SESSION_EXPIRED } from './errors.js'

describe('errorMessage', () => {
  it('says the connection is missing when offline', () => {
    expect(errorMessage(new ApiError(0, 'hors ligne'))).toBe("Pas de connexion. Réessaie dans un moment.")
  })

  it('uses the given offline text when there is one', () => {
    expect(errorMessage(new ApiError(0, 'hors ligne'), OFFLINE_REVIEW)).toBe(
      "Pas de connexion, ta réponse n'est pas enregistrée",
    )
  })

  it('asks to reload on 401', () => {
    expect(errorMessage(new ApiError(401, 'Unauthorized'))).toBe(SESSION_EXPIRED)
    expect(SESSION_EXPIRED).toBe('Connexion expirée, recharge la page')
  })

  it('stays calm and generic otherwise', () => {
    expect(errorMessage(new ApiError(500, 'boom'))).toBe('Un souci du côté du serveur. Réessaie dans un moment.')
    expect(errorMessage(new Error('x'))).toBe('Un souci du côté du serveur. Réessaie dans un moment.')
  })
})
