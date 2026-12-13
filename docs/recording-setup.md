# Recording setup for editable calls

The edit can only use angles that were recorded. Zoom's default cloud recording is "active speaker": one person
full frame at a time, switched by Zoom (often on a one-word "yeah"). These settings give the editor real choices.
Menu names move between Zoom versions; search the settings page for the quoted words.

## Zoom (web settings, Recording tab), do once

| Setting | Why |
|---|---|
| Cloud recording: "Record active speaker, gallery view and shared screen separately", tick **Gallery view** and **Shared screen** as well as Active speaker | Gallery view has every person on camera the whole time, so `scripts/multicam.py` can cut to the talker, hold on reactions and go wide for cross-talk. Shared screen alone lets graphics replace it cleanly. |
| Local recording: "Record a separate audio file for each participant who speaks" | One clean track per person: reliable speaker switching, per-person voice cleanup, and a guest's cough or keyboard can be muted without touching the host. Local recordings save on the host's computer; upload the folder to `raw/<date>-<guest>/`. |
| "Optimize for 3rd party video editor" (local) | Constant frame rate, fewer sync problems. |
| HD video on (Settings, Video) | Zoom sends 720p by default on many plans; punch-ins look soft from 720p. |

If you can only use one method: **local recording, gallery view on screen, separate audio per participant.**
For the best picture, a remote-studio tool that records each person's camera locally (Riverside, Squadcast and
similar) gives 1080p or 4K per person; check the current free tier before relying on it.

## Say and show these, so the call yields Shorts (docs/shorts-playbook.md)

- Say the result first, in one sentence with the number: "I made 40 Facebook ads with one Claude prompt." Then explain.
- Show the output on screen while you say it (the ads, the tool, the comps), with private tabs and names closed.
- Ask the guest "what did that get you, in numbers?" and "what can we show on screen?". Their answer is often the Short.
- Keep reactions. A real "no way" right after the result makes the ending.

## Before you hit record (tell the guest too)

- Sit facing a window or lamp, not with it behind you (Garrett's 13 Nov call: face 30 percent darker than Matt's).
- Wired earbuds or a headset mic beats the laptop mic. Close the door; turn off fans.
- Join from a laptop or desk, not a phone. A phone feed arrives as a narrow vertical strip with black bars;
  the editor fills it with a blurred copy, but it never looks like the others.
- Close browser tabs and email before sharing a screen; tab titles and inbox previews leak private details.
- Say "cut that" out loud after anything that must not be published. It becomes a search term in the sweep.
