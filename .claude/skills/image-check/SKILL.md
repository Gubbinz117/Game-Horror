---
name: image-check
description: Use the free local vision model to review generated images (quality, defects, style match, picking the best of a batch) instead of viewing them yourself.
---
# Local image check

```
python3 tools/look.py scratch/pixel/<name>/*.png --ask "Rate 1-10 for: <criteria from design/style.md>. Flag text, blur, cropping, wrong subject."
```
- To pick a winner from a few: add `--together` and ask "which is best and why, one line".
- Use the scores to decide what to promote or re-roll. Only view an image yourself if the model's answers conflict or a final sign-off really needs your eyes, and then just one.
