import { useEffect, useMemo, useState } from 'react'
import { getVillage } from '../api.js'
import Art from '../components/Art.jsx'
import AfterMove from '../components/AfterMove.jsx'
import FlatScene, { hasFlat, preloadScene } from '../components/FlatScene.jsx'
import Avatar from '../components/Avatar.jsx'
import Banner from '../components/Banner.jsx'
import Button from '../components/Button.jsx'
import Reactions from '../components/Reactions.jsx'
import Seal from '../components/Seal.jsx'
import VillageHead from '../components/VillageHead.jsx'
import { useT } from '../i18n/index.js'
import { errorMessage, sessionExpired } from '../lib/errors.js'
import { activityText, dayOf, publicName, since, standingSpots } from '../lib/village.js'
import './Village.css'

// Activity shown before "Voir plus".
const FIRST = 12

// The square's backdrop, pre-rendered (tools/art/flatten.py): its layers and atlas asked for as soon as this screen's
// code runs, so the square is drawn with the screen. Without them, the SVG as before.
const SCENE = 'scene-village'
preloadScene(SCENE)

// The village square: everyone's avatar standing on the paving, each one a door to their card.
function Square({ learners }) {
  const t = useT()
  const spots = standingSpots(learners.length)
  const standing = learners.slice(0, spots.length)
  return (
    <section className="square" aria-label={t('village.scene', { n: learners.length })}>
      {hasFlat(SCENE) ? (
        <FlatScene name={SCENE} className="square__scene" />
      ) : (
        <Art name={SCENE} className="square__scene" decorative />
      )}
      {standing.map((l, i) => (
        <a
          key={l.id}
          href={`#/village/${l.id}`}
          className={`square__learner${l.me ? ' square__learner--me' : ''}`}
          style={{ left: `${spots[i].left}%`, top: `${spots[i].top}%` }}
          aria-label={t('village.openCard', { name: publicName(l) })}
        >
          <Avatar size={40} bare {...l.avatar} />
          <span className="square__name" aria-hidden="true">
            {l.me ? t('village.you') : publicName(l)}
          </span>
        </a>
      ))}
    </section>
  )
}

function Learner({ learner, last }) {
  const t = useT()
  return (
    <li>
      <a href={`#/village/${learner.id}`} className="card learner">
        <Avatar size={64} {...learner.avatar} />
        <span className="learner__text">
          <span className="learner__name">
            {publicName(learner)}
            {learner.me && <span className="learner__you"> · {t('village.you')}</span>}
          </span>
          <span className="learner__meta">
            {last ? `${activityText(last)}, ${since(last.at)}` : t('village.newcomer')}
          </span>
          {learner.recent_seals.length > 0 && (
            <span className="learner__seals">
              {learner.recent_seals.map((s) => (
                <Seal key={s.key} kanji={s.kanji} size="sm" />
              ))}
              <span className="learner__count">{t('village.seals', { n: learner.seals })}</span>
            </span>
          )}
        </span>
      </a>
    </li>
  )
}

// One thing someone did. `compact`: on their own card, without the avatar.
export function ActivityItem({ activity, person, me, onError, compact = false }) {
  return (
    <li className="activity">
      {!compact && (
        <a href={`#/village/${person.id}`} className="activity__who" tabIndex={-1} aria-hidden="true">
          <Avatar size={40} {...person.avatar} />
        </a>
      )}
      <div className="activity__body">
        <p className="activity__text">
          <a href={`#/village/${person.id}`} className="activity__name">
            {publicName(person)}
          </a>{' '}
          {activityText(activity)}
          {activity.kind === 'achievement' && <Seal kanji={activity.achievement.kanji} size="sm" className="activity__seal" />}
        </p>
        <div className="activity__foot">
          <p className="activity__when">{since(activity.at)}</p>
          <Reactions activity={activity} own={person.id === me} onError={onError} />
        </div>
      </div>
    </li>
  )
}

export default function Village() {
  const t = useT()
  const [data, setData] = useState(null)
  const [banner, setBanner] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [all, setAll] = useState(false)

  useEffect(() => {
    let ignore = false
    getVillage()
      .then((v) => {
        if (ignore) return
        setData(v)
        setBanner('')
      })
      .catch((error) => !ignore && setBanner(errorMessage(error)))
    return () => {
      ignore = true
    }
  }, [attempt])

  const byId = useMemo(() => new Map((data?.learners ?? []).map((l) => [l.id, l])), [data])
  const lastOf = useMemo(() => {
    const out = new Map()
    for (const a of data?.activity ?? []) if (!out.has(a.user_id)) out.set(a.user_id, a)
    return out
  }, [data])
  const me = data ? byId.get(data.me) : null

  return (
    <main className="village">
      <VillageHead active="village" />

      <Banner
        action={
          banner === sessionExpired() ? (
            <Button variant="paper" size="sm" onClick={() => window.location.reload()}>
              {t('common.reload')}
            </Button>
          ) : banner ? (
            <Button variant="paper" size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t('common.retry')}
            </Button>
          ) : null
        }
      >
        {banner}
      </Banner>

      {!data && !banner && <p className="muted">{t('village.loading')}</p>}

      {data && (
        <>
          <Square learners={data.learners} />

          {me && (
            <section className="card village-me" aria-labelledby="village-me">
              <Avatar size={64} {...me.avatar} />
              <div className="village-me__text">
                <h2 id="village-me" className="village-me__name">
                  {publicName(me)}
                </h2>
                <p className="village-me__since">{t('village.since', { date: dayOf(me.since) })}</p>
                <p className="village-me__links">
                  <a href="#/profil" className="link-action">
                    {t('village.editProfile')}
                  </a>
                  <a href={`#/village/${me.id}`} className="link-action">
                    {t('village.myCard')}
                  </a>
                </p>
              </div>
            </section>
          )}

          {/* The lists below the square: drawn in a task of their own, after the move into the village (AfterMove). */}
          <AfterMove minHeight={800} always>
            <section aria-labelledby="village-learners" className="village__section">
              <h2 id="village-learners" className="village__heading">
                {t('village.learners')}
              </h2>
              <p className="village__note">{t('village.noRanking')}</p>
              <ul className="village__list">
                {data.learners
                  .filter((l) => !l.me)
                  .map((l) => (
                    <Learner key={l.id} learner={l} last={lastOf.get(l.id)} />
                  ))}
              </ul>
            </section>

            <section aria-labelledby="village-recent" className="village__section">
              <h2 id="village-recent" className="village__heading">
                {t('village.recent')}
              </h2>
              {data.activity.length === 0 ? (
                <p className="muted">{t('village.empty')}</p>
              ) : (
                <ul className="card activity-list">
                  {(all ? data.activity : data.activity.slice(0, FIRST)).map((a) =>
                    byId.has(a.user_id) ? (
                      <ActivityItem
                        key={a.id}
                        activity={a}
                        person={byId.get(a.user_id)}
                        me={data.me}
                        onError={() => setBanner(t('village.reactFailed'))}
                      />
                    ) : null,
                  )}
                </ul>
              )}
              {!all && data.activity.length > FIRST && (
                <Button variant="indigo" size="sm" onClick={() => setAll(true)}>
                  {t('village.more')}
                </Button>
              )}
            </section>
          </AfterMove>
        </>
      )}
    </main>
  )
}
