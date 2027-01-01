# Strange Curve voice (read by the yt-* skills)

These rules win over anything in a yt-* skill. On a scheduled run there is nobody to ask: skip the skills' questions
("ship it, or change it?", "send three videos") and carry on with the daily editor's own steps.

- **Viewer:** someone scrolling at home who likes a true, odd story and knows nothing about the subject.
- **Voice:** calm documentary narrator, third person, short plain sentences of 20 words or fewer. Nobody appears on camera.
  Never "I", never an invented personal result, no "hey guys", no "subscribe" or "follow" line.
- **Shape:** `agent/STYLE_V2.md` decides: first line of 8 words or fewer, 85-100 words, held answer, loop ending.
  The skills' advice to announce the payoff, or to close on an ask, does not apply.
- **Claims:** every fact has a source, per `agent/DAILY_EDITOR.md`. Never add a number, a loss or a danger to score better.
  Money stories report findings, never advice.
- **Words and names:** pronunciation and proofreading steps in `agent/DAILY_EDITOR.md` always run.
- **Never use:** unlock, game-changer, insane, mind-blowing, you won't believe, dive in.

`hookscore.py` is a prompt for ideas, not a judge. On 1 Jan 2027 its scores showed no link with results on our 20 YouTube
videos with 10+ views (rank correlation with average % viewed 0.10, with views -0.14), and it marks down lines under 9
words, which our style requires. The same goes for the `title.py` score (-0.10 with views); its truncation and
thumbnail-repeat warnings are still worth reading.
`retention.py` calls looping Shorts "severe" because replays start their curve above 100%; trust only its drop times.
