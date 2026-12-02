import { describe, expect, it } from 'vitest'
import { setLanguage } from '../i18n/index.js'
import anchors from '../art/avatar-anchors.json'
import {
  ACCESSORY_SLOT,
  BANDANA_HEX,
  accessoryStyle,
  backgroundScene,
  bandanaHex,
  groupAchievements,
  lockedChoices,
  profileBody,
  profileSaveError,
  sceneCrop,
  unlockedFirst,
  unlockLine,
} from './avatar.js'

const at = (month, h) => new Date(2026, month - 1, 10, h, 0)

describe('accessoryStyle', () => {
  it('places a hat on the top of the head, as wide as the head', () => {
    // kon top [100, 47, 100]
    expect(accessoryStyle(anchors, 'kon', 'top')).toEqual({ left: '50%', top: '19.583%', width: '50%' })
  })

  it('places glasses on the line of the eyes', () => {
    // ken eyes [100, 105, 80]
    expect(accessoryStyle(anchors, 'ken', 'eyes')).toEqual({ left: '50%', top: '43.75%', width: '40%' })
  })

  it('puts a held object between the paws, 200 wide for everyone', () => {
    // obaachan hand [100, 198, 200]
    expect(accessoryStyle(anchors, 'obaachan', 'hand')).toEqual({ left: '50%', top: '82.5%', width: '100%' })
  })

  it("falls back to Kon's anchors for an unknown character", () => {
    expect(accessoryStyle(anchors, 'godzilla', 'top')).toEqual(accessoryStyle(anchors, 'kon', 'top'))
  })

  it('gives null for an unknown slot', () => {
    expect(accessoryStyle(anchors, 'kon', 'tail')).toBeNull()
  })

  it('has the three slots for all twelve characters', () => {
    const ids = ['kon', 'ken', 'yuki', 'obaachan', 'gensan', 'mike', 'shika', 'kero', 'tsuru', 'saru', 'rai', 'kuma']
    for (const id of ids) for (const slot of ['top', 'eyes', 'hand']) expect(accessoryStyle(anchors, id, slot)).not.toBeNull()
  })

  it('knows the slot of every accessory', () => {
    expect(Object.keys(ACCESSORY_SLOT)).toHaveLength(12)
    expect(new Set(Object.values(ACCESSORY_SLOT))).toEqual(new Set(['top', 'eyes', 'hand']))
  })
})

describe('bandana colour', () => {
  it('has the eight colours', () => {
    expect(Object.keys(BANDANA_HEX)).toEqual(['vermillon', 'indigo', 'matcha', 'sakura', 'kaki', 'fuji', 'sumi', 'kin'])
  })

  it("prefers the catalogue's hex, falls back to vermilion", () => {
    expect(bandanaHex('matcha', [{ id: 'matcha', hex: '#123456' }])).toBe('#123456')
    expect(bandanaHex('matcha')).toBe('#7a9a3a')
    expect(bandanaHex('nope')).toBe('#c63a22')
  })
})

describe('backgroundScene', () => {
  it('sanctuaire follows the season and the hour', () => {
    expect(backgroundScene('sanctuaire', at(12, 8))).toBe('scene-hiver-matin')
    expect(backgroundScene('sanctuaire', at(10, 21))).toBe('scene-nuit')
    expect(backgroundScene('sanctuaire', at(4, 13))).toBe('scene-printemps-jour')
  })

  it('a season is shown by day, autumn keeps the original name', () => {
    expect(backgroundScene('printemps', at(12, 22))).toBe('scene-printemps-jour')
    expect(backgroundScene('ete', at(12, 22))).toBe('scene-ete-jour')
    expect(backgroundScene('automne', at(12, 22))).toBe('scene-jour')
    expect(backgroundScene('hiver', at(7, 8))).toBe('scene-hiver-jour')
  })

  it('nuit is the current season at night', () => {
    expect(backgroundScene('nuit', at(7, 12))).toBe('scene-ete-nuit')
    expect(backgroundScene('nuit', at(10, 12))).toBe('scene-nuit')
  })

  it('cuisine is the kitchen, an unknown id is the shrine', () => {
    expect(backgroundScene('cuisine', at(1, 12))).toBe('scene-cuisine')
    expect(backgroundScene('fuji', at(1, 12))).toBe('scene-hiver-jour')
  })
})

describe('unlockLine', () => {
  it('says what is new', () => {
    expect(unlockLine({ kind: 'accessory', id: 'mugiwara', label_fr: 'Chapeau de paille' })).toBe('Nouveau : chapeau de paille')
    expect(unlockLine({ kind: 'background', id: 'hiver', label_fr: 'Le sanctuaire en hiver' })).toBe('Nouveau : le sanctuaire en hiver')
    expect(unlockLine({ kind: 'character', id: 'mike', label_fr: 'Mike' })).toBe('Nouveau : Mike')
    expect(unlockLine({ kind: 'bandana', id: 'sakura', label_fr: 'Sakura' })).toBe('Nouveau : foulard Sakura')
  })

  it('says it in English with the English labels the server sends', () => {
    setLanguage('en')
    expect(unlockLine({ kind: 'accessory', id: 'mugiwara', label_fr: 'Straw hat' })).toBe('New: straw hat')
    expect(unlockLine({ kind: 'bandana', id: 'fuji', label_fr: 'Wisteria' })).toBe('New: Wisteria bandana')
    expect(unlockLine({ kind: 'character', id: 'mike', label_fr: 'Mike' })).toBe('New: Mike')
  })
})

describe('groupAchievements', () => {
  it('groups in display order and keeps the order inside a group', () => {
    const list = [
      { key: 'a', group: 'mots' },
      { key: 'b', group: 'premiers-pas' },
      { key: 'c', group: 'mots' },
      { key: 'd', group: 'inconnu' },
    ]
    expect(groupAchievements(list)).toEqual([
      { group: 'premiers-pas', title: 'Premiers pas', items: [list[1]] },
      { group: 'mots', title: 'Mots retenus', items: [list[0], list[2]] },
      { group: 'inconnu', title: 'inconnu', items: [list[3]] },
    ])
  })
})

describe('profileBody', () => {
  it('sends null for an empty nickname and trims the others', () => {
    const draft = { nickname: '  ', character: 'kon', bandana: 'indigo', accessory: undefined, background: 'nuit' }
    expect(profileBody(draft)).toEqual({ nickname: null, character: 'kon', bandana: 'indigo', accessory: null, background: 'nuit' })
    expect(profileBody({ ...draft, nickname: ' Bri ' }).nickname).toBe('Bri')
  })
})

describe('lockedChoices', () => {
  const catalog = {
    characters: [{ id: 'kon', unlocked: true }, { id: 'mike', unlocked: false, label_fr: 'Mike', unlock_title_fr: 'Première histoire' }],
    bandanas: [{ id: 'vermillon', unlocked: true }],
    accessories: [{ id: 'megane', unlocked: false, label_fr: 'Lunettes rondes', unlock_title_fr: '10 mots retenus' }],
    backgrounds: [{ id: 'sanctuaire', unlocked: true }],
  }

  it('lists the locked parts of the draft', () => {
    const draft = { character: 'mike', bandana: 'vermillon', accessory: 'megane', background: 'sanctuaire' }
    expect(lockedChoices(draft, catalog).map((c) => c.id)).toEqual(['mike', 'megane'])
  })

  it('is empty when everything is unlocked or there is no accessory', () => {
    expect(lockedChoices({ character: 'kon', bandana: 'vermillon', accessory: null, background: 'sanctuaire' }, catalog)).toEqual([])
    expect(lockedChoices({ character: 'kon' }, null)).toEqual([])
  })
})

describe('sceneCrop', () => {
  it('keeps the box shape (5:6) for every scene', () => {
    for (const scene of ['scene-jour', 'scene-hiver-nuit', 'scene-cuisine']) {
      const [, , w, h] = sceneCrop(scene).split(' ').map(Number)
      expect(h / w).toBeCloseTo(1.2)
    }
  })
})

describe('unlockedFirst', () => {
  it('puts what can be worn first, keeping the order', () => {
    const list = [{ id: 'a', unlocked: false }, { id: 'b', unlocked: true }, { id: 'c', unlocked: false }, { id: 'd', unlocked: true }]
    expect(unlockedFirst(list).map((e) => e.id)).toEqual(['b', 'd', 'a', 'c'])
  })
})

describe('profileSaveError', () => {
  it('maps the server detail', () => {
    expect(profileSaveError('Locked accessory: megane')).toBe("Ce choix n'est pas encore débloqué.")
    expect(profileSaveError('Unknown character: godzilla')).toBe("Ce choix n'est pas encore débloqué.")
    expect(profileSaveError([{ loc: ['body', 'nickname'], msg: 'too long' }])).toBe("Ce pseudo n'est pas valable (1 à 40 caractères).")
    expect(profileSaveError('Nickname must be 1 to 40 characters')).toBe("Ce pseudo n'est pas valable (1 à 40 caractères).")
    expect(profileSaveError([{ loc: ['body', 'nickname'], msg: 'Value error, nickname cannot hold an @: others would read it as an e-mail address' }]))
      .toBe('Pas de @ dans un pseudo : les autres le prendraient pour une adresse e-mail.')
  })
})
