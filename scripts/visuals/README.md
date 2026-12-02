# Visuals

`build.py` draws every README and marketing image from the codelegate design system tokens, with Geist subset and embedded so the SVGs render the same everywhere.

```
pip install fonttools brotli
python3 scripts/visuals/build.py                      # docs/images/*.svg
python3 scripts/visuals/build.py --preview /tmp/p     # plus 2x PNG previews (needs Chrome)
python3 scripts/visuals/build.py --social             # plus docs/images/social.png (GitHub social preview, 1280x640)
```

Rules the script enforces: text that would overflow its box stops the build. Rules it can't: keep node titles to 2–3 words, subtitles to 4, one accent element per image (the wake-up or the task in flight), nothing below 13px at 1x in mobile images.

Geist and Geist Mono are © Vercel, under the SIL Open Font License (`fonts/OFL.txt`).

## Logos

`logos/` holds the official Claude, GrokBot and ChatGPT app icons, used only to name the agents codelegate works with. They belong to their owners (Anthropic, xAI, OpenAI); don't modify them or use them to suggest endorsement.
