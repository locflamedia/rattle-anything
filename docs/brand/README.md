# Brand kit

<img src="brand-kit.png" alt="The brand kit on one sheet">

**The idea.** A rattlesnake gains a segment of its rattle each time it sheds its skin. Here, each endpoint that leaves the
old service adds one. The mark, the social card and the figure that `rattle-anything status --svg` draws are the same
rattle, so the figure in your README shows how far *your* move has come.

## Files

| File | For |
|---|---|
| `lockup-light.svg`, `lockup-dark.svg` (and `.png`) | Name and mark together, on light and on dark grounds |
| `mark.svg`, `mark-on-dark.svg`, `mark-one-colour.svg` | The mark alone, 48 px and up |
| `mark-small.svg`, `icon-small.svg`, `favicon.ico` | Under 48 px: three segments, no tongue |
| `icon.svg`, `icon-512.png` | Avatars and app icons |
| `social-preview.png` | Link previews, 1280 by 640 |
| `tokens.json` | Colours and fonts |
| `build.py` | Draws all of the above |

## Colour

A colour of the rattle always means a state. Next to a colour there is always a word or a number, because Mojave and Alarm
look alike to some people.

| Name | Value | Means |
|---|---|---|
| Mojave | `#A9C25D`, on light grounds Moss `#8DA83F` | proved |
| Keratin | `#D9C58C` | matches |
| Alarm | `#FF4B2B` | differs, and nothing else |
| Ink | `#17200F` | text, dark ground |
| Bone | `#EEF0E4` | light ground |

An endpoint that is still on the original is a dashed outline. One that differs also jumps out of line.

## Type

[Gabarito](https://fonts.google.com/specimen/Gabarito) 800 for names and headings, 500 for sentences.
[Martian Mono](https://fonts.google.com/specimen/Martian+Mono) for routes, counts and commands. Both are under the SIL Open
Font License. The files here hold outlines, so nobody needs the fonts to see them.

## Please don't

- Draw the snake with other colours, an outline, a shadow or a gradient.
- Use Alarm for a button, a heading or decoration.
- Colour a segment that no replay backs.
- Put the mark next to Anthropic's or Rattle's name in a way that suggests they made or endorse this tool.

## Change it

```sh
uv run --with fonttools docs/brand/build.py
```

Edit the numbers in `build.py` or `tokens.json` and run it again. Never edit an SVG by hand.

The kit is under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): use it, change it and share it, and say where it
came from. A fork that goes its own way should pick its own name and mark.
