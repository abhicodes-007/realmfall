import { ABILITIES } from '../game/data';
import type { Cast, Kind } from '../game/types';

/** Enough of an entity to name the recipient of a companion's cast. */
export interface CastSubject {
  id: number;
  name: string;
  kind: Kind;
  named?: boolean;
}

export interface CompanionCastLine {
  /** "Mend → You", or just the ability when the target must stay unnamed. */
  label: string;
  /** 0–1 while a spell or shot is timing. Null for an instant, which has no bar. */
  progress: number | null;
  heal: boolean;
}

/**
 * What a hired companion's frame says about the cast they are in.
 * A hidden hostile is passed with `visible` false so their name stays off the line.
 */
export function companionCastLine(
  caster: { id: number },
  cast: Cast,
  now: number,
  playerId: number,
  target: CastSubject | undefined,
  visible: boolean,
): CompanionCastLine {
  const ab = ABILITIES[cast.ab];
  const ability = ab?.name ?? cast.ab;
  const span = cast.end - cast.start;
  const progress = ab?.cast && ab.cast > 0 && span > 0
    ? Math.min(1, Math.max(0, (now - cast.start) / span))
    : null;
  const who = target && visible ? recipientName(caster, target, playerId) : null;
  return { label: who ? `${ability} → ${who}` : ability, progress, heal: !!ab?.heal };
}

function recipientName(caster: { id: number }, target: CastSubject, playerId: number): string {
  if (target.id === playerId) return 'You';
  if (target.id === caster.id) return 'Self';
  if (target.kind === 'mob' && !target.named) return target.name.length ? target.name[0].toUpperCase() + target.name.slice(1) : target.name;
  if (target.kind === 'door') return `Gate of ${target.name}`;
  return target.name;
}
