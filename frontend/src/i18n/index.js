// A small home-made i18n: t(key, vars) reads the dictionary of the current language.
// The language is the profile's choice ('fr' | 'en'), or the device's when there is none
// (navigator.language starting with 'fr' -> French, anything else -> English).
import { useSyncExternalStore } from 'react'
import fr from './fr.js'

export const LANGUAGES = ['fr', 'en']
// French is the fallback of every key, so it is always there. English comes in its own chunk, fetched when it is
// the language shown (main.jsx waits for it before the first render): a French learner never downloads it.
const DICTIONARIES = { fr }
const LOADERS = { en: () => import('./en.js') }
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
let loaded = 0 // Bumped when a dictionary arrives, so useT re-renders with it.
const listeners = new Set()

function notify() {
  for (const fn of listeners) fn()
}

// Texts of a lazy screen (`{fr: {...}, en: {...}}`), added when its chunk loads so they stay out of the main chunk
// (i18n/episodes.js). Kept apart from the dictionaries: the English one may land after them.
const PARTS = { fr: {}, en: {} }
export function addTexts(part) {
  for (const lang of LANGUAGES) Object.assign(PARTS[lang], part?.[lang] ?? {})
}

function lookup(lang, name) {
  const dict = DICTIONARIES[lang] ?? DICTIONARIES.fr
  return dict[name] ?? PARTS[lang]?.[name]
}

// For tests and tools that have the dictionary at hand: no fetch.
export function registerDictionary(lang, dict) {
  DICTIONARIES[lang] = dict
}

// Fetches the dictionary of `lang` (the language shown by default) if it is not there yet. Until it lands, t()
// answers in French. Never rejects: a failed fetch leaves the French text and is tried again on the next change.
export function loadDictionary(lang = language) {
  if (DICTIONARIES[lang] || !LOADERS[lang]) return Promise.resolve()
  return LOADERS[lang]()
    .then((module) => {
      DICTIONARIES[lang] = module.default
      loaded += 1
      notify()
    })
    .catch(() => {})
}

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
  notify()
  loadDictionary(nextLanguage)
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
  return lookup(lang, key) !== undefined || lookup(lang, `${key}_one`) !== undefined
}

// t('home.reviews', {n: 3}) -> "3 révisions". With a number `n`, the key's _one or _other form is
// used when it exists. {name} placeholders are filled from vars. A missing key falls back to French,
// then to the key itself.
export function t(key, vars, lang = language) {
  let name = key
  if (vars && typeof vars.n === 'number') {
    const form = `${key}_${pluralForm(lang, vars.n)}`
    if (lookup(lang, form) !== undefined) name = form
  }
  const text = lookup(lang, name) ?? lookup('fr', name) ?? key
  if (!vars) return text
  return text.replace(/\{(\w+)\}/g, (match, v) => (v in vars ? String(vars[v]) : match))
}

// In a component: re-renders it when the language changes, and returns t.
const textVersion = () => `${language}|${loaded}`

export function useT() {
  useSyncExternalStore(subscribe, textVersion, textVersion)
  return t
}

// In a component: {language, setting}, re-rendered on change.
export function useLanguage() {
  const lang = useSyncExternalStore(subscribe, getLanguage, getLanguage)
  const choice = useSyncExternalStore(subscribe, getLanguageSetting, getLanguageSetting)
  return { language: lang, setting: choice }
}
