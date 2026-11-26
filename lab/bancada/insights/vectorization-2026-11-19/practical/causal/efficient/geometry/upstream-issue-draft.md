# [bug]: Lanczos-resampled rotated rectangle develops wavy straight edges

Inkvec 0.3.1, commit `063398552190e9e8a1077338d6cbc4e902c387ed`, Linux x86_64, release build.

A 128 × 128 opaque PNG made from a rotated rectangle has straight sides before rasterization. Inkvec produces visibly wavy edges and a fragmented label map. The repro uses author-created geometry and needs no external image.

Save this as `rectangle.svg`:

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128"><rect width="128" height="128" fill="white"/><rect x="26.3" y="39.7" width="75.4" height="48.6" transform="rotate(27 64 64)" fill="#18374d"/></svg>
```

```sh
rsvg-convert -w 1024 -h 1024 rectangle.svg > rectangle-1024.png
python3 -c 'from PIL import Image; Image.open("rectangle-1024.png").convert("RGBA").resize((128,128), Image.Resampling.LANCZOS).save("rectangle.png")'
inkvec rectangle.png --mode quality --restore off --sr off -o traced.svg
```

Expected behavior is a smooth straight boundary on each side, within the uncertainty of the raster. On librsvg 2.62.1, the reference PNG SHA-256 is `6cd672bc0f11884a3110d05800ca606af741725549f07f5598c4edce19b3c8fe`. PNG encoder versions can change the file bytes.

The default run reported 30 faces. A local opt-in experiment restricted to the opaque path changed how small components choose a neighbor, considering color agreement alongside the contact count. It produced nine faces and reduced raster RGB MAE on this image from 1.486 to 0.289 on a 0–255 scale. A reverse ablation in [Trazor's planar front end](https://github.com/PhenX/Trazor/blob/090b914086c5de2027b20c08e2b48c73e0e69c25/packages/raster/src/ink/regions.ts#L695) restored the fragmented map when its contact-only path was used. The outline stroke reconstruction is a separate effect that showed up on other images.

Would a focused regression fixture and a narrow change to the component merge be useful? The result is from a small local corpus. One camera icon in another test gained small components with the color-aware change alone, so I would run the full Inkvec regression gate before proposing a default change.
