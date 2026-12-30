# Design notes: items, combat, health

Items, combat and health are notes only: none of it is implemented yet.

## Story of the place (decided, in the game)

- The outbreak has only just begun, during a big sale. The mall was packed.
- It must never read as a long-abandoned building.
- The game opens by showing the whole mall intact, so an undamaged copy of the map is kept (`before`).

## Opening (decided, not in the game yet)

- Semi-playable. A group of friends arrives for the opening event of a new shop on the top floor.
- The whole way there runs in the engine, on the intact map (`before`), with dialogue.
- The player looks around freely but cannot walk or attack.
- It lasts a few minutes. Its only job is to set the mood.
- The shop is **íris** (working name), in the game already: Apple-style, all white, the largest in the mall, top floor. It sells virtual and augmented reality.
- íris is super high-tech and futuristic, not a realistic VR shop. Its glasses are **portable**: no cables, ceiling arms, running decks or waist rings.
- Characters are on hold: the user is still deciding. Do not add any.

## Items and combat (decided, not in the game yet)

| Topic | Rule |
| --- | --- |
| Light | Infinite for now |
| Battery | Found on shop shelves. Feeds only the taser. The player carries up to 10 |
| Taser | The only weapon. 1 battery = 1 discharge |
| Stealth attack | Electrocutes the enemy. The player loses no health |
| Grabbed, with a battery | Counter-attack with the taser. The player loses 20% of full health |
| Grabbed, no battery | The player loses 60% of full health and escapes. A second grab like this is death |
| Platforms | Desktop first. Mobile too: touch controls, graphics presets and a separate resolution setting are in the game |
| Enemies | Zombies, style not defined yet. Some come out of closed shops |

With 100 health, plain subtraction gives all of the above, with no special case for the second grab.

## Suggested, not decided

- About 2 s without further grabs after an escape, with the enemy stunned or pushed back, so that two enemies cannot chain grabs.
- A healing item found in shops, so that one grab without a battery does not decide the rest of the run.
- A lit lighter gives the player away. As light is infinite, this would give a reason to put it out.

## Open questions

- The mall was crowded: where did everyone go? Bodies, crowds locked in shops, or zombies? There are blood trails but no bodies, waiting for the zombie style.
- The opening: who are the friends, how many, and do they and the crowd have a visual style?
- The opening: does the outbreak start on screen, or does it cut from the party to the dark mall?
- Is the light always the lighter, or does the player also find a flashlight?
- Does a counter-attack kill the enemy, or only stun it?
- Do batteries on shelves come back, and are they in the same places in every run?
