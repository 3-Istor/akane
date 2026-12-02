// A small home-made i18n: t(key, vars) reads the dictionary of the current language.
// The language is the profile's choice ('fr' | 'en'), or the device's when there is none
// (navigator.language starting with 'fr' -> French, anything else -> English).
import { useSyncExternalStore } from 'react'
import en from './en.js'
import fr from './fr.js'

export const LANGUAGES = ['fr', 'en']
const DICTIONARIES = { fr, en }
// The profile's choice, kept on the device so the first screen is already in the right language.
const STORAGE_KEY = 'akane.language'

export function deviceLanguage(nav = globalThis.navigator) {
  return String(nav?.language ?? '').toLowerCase().startsWith('fr') ? 'fr' : 'en'
}

export function effectiveLanguage(setting, nav) {
  return LANGUAGES.includes(setting) ? setting : deviceLanguage(nav)
}

function readSetting() {
  try {
    const value = globalThis.localStorage?.getItem(STORAGE_KEY)
    return LANGUAGES.includes(value) ? value : null
  } catch {
    return null
  }
}

function saveSetting(value) {
  try {
    if (value) globalThis.localStorage?.setItem(STORAGE_KEY, value)
    else globalThis.localStorage?.removeItem(STORAGE_KEY)
  } catch {
    // Private mode: the choice lasts until the page is reloaded (the server keeps it too).
  }
}

let setting = readSetting()
let language = effectiveLanguage(setting)
const listeners = new Set()

function applyToDocument() {
  if (typeof document !== 'undefined') document.documentElement.lang = language
}
applyToDocument()

// The language shown: 'fr' or 'en'.
export function getLanguage() {
  return language
}

// The profile's choice: 'fr', 'en', or null for the device's language.
export function getLanguageSetting() {
  return setting
}

// Applies a choice at once (null: the device's language) and tells every screen.
export function setLanguage(value) {
  const next = LANGUAGES.includes(value) ? value : null
  saveSetting(next)
  const nextLanguage = effectiveLanguage(next)
  if (next === setting && nextLanguage === language) return
  setting = next
  language = nextLanguage
  applyToDocument()
  for (const fn of listeners) fn()
}

// The profile's language as the server sends it (GET /api/me, /api/profile): absent means unknown.
export function adoptServerLanguage(data) {
  if (data && typeof data === 'object' && 'language' in data) setLanguage(data.language)
  return data
}

export function subscribe(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

// French: 0 and 1 take the singular. English: only 1 does.
export function pluralForm(lang, n) {
  if (lang === 'fr') return Math.abs(n) < 2 ? 'one' : 'other'
  return n === 1 ? 'one' : 'other'
}

export function has(key, lang = language) {
  const dict = DICTIONARIES[lang]
  return key in dict || `${key}_one` in dict
}

// t('home.reviews', {n: 3}) -> "3 révisions". With a number `n`, the key's _one or _other form is
// used when it exists. {name} placeholders are filled from vars. A missing key falls back to French,
// then to the key itself.
export function t(key, vars, lang = language) {
  const dict = DICTIONARIES[lang] ?? DICTIONARIES.fr
  let name = key
  if (vars && typeof vars.n === 'number') {
    const form = `${key}_${pluralForm(lang, vars.n)}`
    if (form in dict) name = form
  }
  const text = dict[name] ?? DICTIONARIES.fr[name] ?? key
  if (!vars) return text
  return text.replace(/\{(\w+)\}/g, (match, v) => (v in vars ? String(vars[v]) : match))
}

// In a component: re-renders it when the language changes, and returns t.
export function useT() {
  useSyncExternalStore(subscribe, getLanguage, getLanguage)
  return t
}

// In a component: {language, setting}, re-rendered on change.
export function useLanguage() {
  const lang = useSyncExternalStore(subscribe, getLanguage, getLanguage)
  const choice = useSyncExternalStore(subscribe, getLanguageSetting, getLanguageSetting)
  return { language: lang, setting: choice }
}
