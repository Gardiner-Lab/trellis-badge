# 5. Using the badge

## Unplugged: a nametag

E-paper keeps its image without power. Whatever the badge showed when you unplugged it stays on the
screen, so the last thing shown should be the nametag. The badge goes back to the nametag by itself
after 90 seconds without a button press (adjustable in the setup app).

## Plugged in: the apps

Plug the badge into any USB power: a laptop, a phone charger or a power bank. The two buttons below the
screen work everywhere the same way:

| Button | Does |
|---|---|
| **Left (L)** | next / cycle |
| **Right (R)** | select / open |
| **Both together** | back (app → menu → nametag) |
| **Hold** a button ~1 s | its second action (shown on screen) |

The bottom line of every screen says what the buttons do right now. From the nametag, any button opens
the menu:

![The app menu](images/screens/menu.png)

| App | What it does | Buttons |
|---|---|---|
| **Timer** | Countdown with presets. Keeps running in the background; when it ends, the alarm screen jumps to the front and the LEDs flash. | Pick: L next preset (hold: previous), R start. Running: L +1 min, R pause, hold R stop. Alarm: any button. |
| **Stopwatch** | Counts up, with laps. Keeps running in the background. | Running: L lap, R stop. Stopped: L reset, R start. |
| **Counter** | Two tallies, e.g. blue/white colonies or live/dead cells. Saved when unplugged. | L +1 left, R +1 right, hold L undo, hold R twice reset both. |
| **Status** | Sets the message on the nametag. | L next (hold: previous), R set. |
| **Nametag** | Choose which of your nametags to wear. | L next, R wear. |
| **Reflex** | Reaction game on the LEDs. Solo (best time saved) or Duel (left vs right player, first to 5). | L solo/duel, R start; press when the lights come on. |
| **Echo** | Memory game: repeat the growing left/right light sequence. | L = left light, R = right light. |
| **Drift** | Puff a dandelion seed through gaps in the grass. Slow-motion, since e-paper redraws about twice a second. | Any button puffs upward. |

### Screens

All screenshots below are framebuffer dumps from a real badge (`tests/screens*.py`).

**Timer:** pick a preset, running, paused, and the alarm screen (counting overtime).
![Timer](images/screens/timer.png)

**Stopwatch** (running with laps, stopped) and **Counter** (normal, and after the first long press of R:
hold again to reset).
![Stopwatch](images/screens/stopwatch.png)
![Counter](images/screens/counter.png)

**Status** app and **Nametag** app (choosing which nametag to wear).
![Status and Nametag apps](images/screens/status_nametag_app.png)

**Nametags** as they stay on the screen: with text lines, with small icons, and with a long and a short status.
![Nametags](images/screens/nametag.png)

**Reflex:** solo intro, waiting for the lights, a result, and a duel round.
![Reflex](images/screens/reflex.png)

**Echo:** intro, watching the lights, your turn, game over.
![Echo](images/screens/echo.png)

**Drift:** intro, two moments of a run, and game over.
![Drift](images/screens/drift.png)

### Status

Fixed statuses are set with R. **Fill-in templates** (shown with blanks, e.g. "Gel running until __:__")
open a second screen:

- **Minutes** (`{min}`): L adds 5 minutes, hold L adds 30.
- **Clock times** (`{time}`): L adds 15 minutes, hold L adds 1 hour. The starting time is about 30 minutes
  from now. The badge only knows the time if it was sent to from the setup app since it was plugged
  in; otherwise it starts at 12:00 and shows "no clock".
- **R** puts the finished message on the nametag.

## LEDs

The left LED blinks briefly to acknowledge a button press. Both LEDs flash when the timer alarm goes off.
The games use them as their lights.

## Safe mode

Hold **both** buttons while plugging the badge in: the LEDs flash once and the firmware doesn't start.
Use this if the badge misbehaves and you need to reach it from a computer (e.g. to reinstall the
firmware).
