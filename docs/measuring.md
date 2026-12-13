# Measuring

## A. Body measurements (preferred)

Measure over thin underwear, tape snug but not tight, wearer standing relaxed.
Tie a narrow elastic around the natural waist first; it is the reference line
for back length, front length and hip depth.

| key | German | how |
|---|---|---|
| `bust` | Brustumfang | horizontally over the fullest point |
| `waist` | Taillenumfang | at the elastic |
| `hip` | Hüftumfang | horizontally over the fullest point of the seat |
| `neck` | Halsumfang | at the base of the neck |
| `back_length` | Rückenlänge | nape (prominent vertebra) straight down to the elastic |
| `front_length` | Vordere Länge | side neck point over the bust point down to the elastic |
| `shoulder_length` | Schulterlänge | side neck point to shoulder point (bone tip) |
| `back_width` | Rückenbreite | across the back between the arm creases, ~10 cm below the nape |
| `chest_width` | Brustbreite | across the front between the arm creases, above the bust |
| `bust_point_distance` | Brustpunktabstand | between the bust points |
| `bust_depth` | Brusttiefe | side neck point to bust point |
| `waist_to_hip` | Hüfttiefe | elastic down to the hip line, at the side |
| `waist_to_knee` | Knielänge | elastic to the knee, at the side |
| `height` | Körpergröße | without shoes |

## B. From a garment (surprise mode)

Choose a woven (non-stretch), well-fitting dress or blouse/skirt with a waist
seam. Lay it flat, buttoned/zipped, smooth but not stretched.

| key | measure on the garment |
|---|---|
| `bust` | flat width 2.5 cm below the armholes × 2 |
| `waist` | flat width at the waist seam × 2 |
| `hip` | flat width 20 cm below the waist seam × 2 (skirt or dress) |
| `back_length` | centre-back neck seam to waist seam |
| `shoulder_length` | shoulder seam, neckline to armhole seam |

Set `fit: fitted` for a close-fitting garment, `regular` for an easy one; the
loader subtracts typical ease and fills missing body measures from an
approximate size table (`measurements.size_table_estimate`). Expect ±1–2 cm
error — enough for a design preview and a toile, not for a final garment
without a fitting.
