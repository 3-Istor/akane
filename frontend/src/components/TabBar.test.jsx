import { describe, expect, it } from 'vitest'
import { ROUTE_NAMES } from '../router.js'
import { TABS, tabFor } from './TabBar.jsx'

describe('TabBar', () => {
  it('keeps four tabs: Aujourd’hui, Lire, Pratiquer, Moi', () => {
    expect(TABS.map((x) => x.route)).toEqual(['home', 'stories', 'practice', 'me'])
    expect(TABS.map((x) => x.label)).toEqual(['tab.today', 'tab.read', 'tab.practice', 'tab.me'])
  })

  it('lights Moi on the village, its parts, a card, the profile, Mon bilan, Réglages, Expériences and the dashboard', () => {
    for (const route of ['village', 'place', 'ideas', 'villager', 'profile', 'bilan', 'bilanView', 'bilanWord', 'carnet', 'settings', 'labo', 'admin'])
      expect([route, tabFor(route)]).toEqual([route, 'me'])
  })

  it('lights Pratiquer on every exercise and on Mes erreurs', () => {
    for (const route of ['mistakes', 'pitfalls', 'kanjiList', 'kanji', 'writing', 'twins', 'twin', 'atelier', 'jlpt', 'scenes', 'survival'])
      expect([route, tabFor(route)]).toEqual([route, 'practice'])
  })

  it('shows no bar on an activity', () => {
    for (const route of ['session', 'story', 'placement', 'dojo', 'jlptTest', 'jlptDrill', 'vigil', 'scene']) expect(tabFor(route)).toBeNull()
  })

  it('knows every route: a tab or, on purpose, none', () => {
    const activities = ['session', 'story', 'placement', 'dojo', 'jlptTest', 'jlptDrill', 'jlptListening', 'vigil', 'scene', 'monde', 'konExtra', 'episode', 'atelierLesson', 'kana', 'notFound']
    for (const route of ROUTE_NAMES) expect([route, tabFor(route) !== null || activities.includes(route)]).toEqual([route, true])
  })
})
