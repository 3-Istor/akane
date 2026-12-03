import { getProfile } from '../api.js'
import { announceUnlocked } from './unlocked.js'

// The learner's profile. Seals earned by past progress are caught up here and shown. Kept out of
// screens/Profile.jsx so Home can show the avatar without carrying the profile editor.
export async function loadProfile() {
  const profile = await getProfile()
  announceUnlocked(profile?.unlocked)
  return profile
}
