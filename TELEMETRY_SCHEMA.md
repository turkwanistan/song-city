# Telemetry Schema 0.1

Schema version `0.1` is frozen for the MVP. Dense frame arrays live in `frames.npz`; sparse/global structure lives in `telemetry.json`; human-readable highlights live in `report.json`.

## Timeline and normalization

- Canonical analysis rate: 22,050 Hz mono, while stereo-derived features are retained before downmix.
- Canonical frame hop: 441 samples = 20 ms = ~50 Hz. Window: 1,024 samples.
- Robust normalized series use the 5th percentile as 0 and 95th percentile as 1, clamped to `[0,1]`. Constant/degenerate series normalize to 0. For positive-valued series, “degenerate” includes a 5th–95th percentile span no larger than 10% of the median; this prevents tiny analysis-window wobble in effectively steady signals from being exaggerated into full-range visual motion. Percentiles are deterministic linear interpolation over sorted finite values.
- Spectral band values and chroma are per-frame proportions and therefore already bounded; they are not percentile-rescaled.
- Raw values are retained when their units are meaningful.
- RMS/dB RMS are not LUFS. When FFmpeg is available, integrated LUFS and loudness range are measured from the original source audio with the EBU R128 filter; they remain nullable if a finite measurement is unavailable. Diagnostic momentary/short-term maxima may also be retained.

## Frequency bands

| Name | Hz range | Meaning / likely Song City use |
|---|---:|---|
| `bass` | 20–250 | sub/bass weight; foundations, mass, low structures |
| `low_mid` | 250–500 | body/warmth; block density |
| `mid` | 500–2000 | core musical body; general occupancy |
| `upper_mid` | 2000–4000 | presence/edge; facade activity |
| `treble` | 4000–7500 | brightness/detail; lights/ornament |
| `air` | 7500–11025 | very high-frequency air/noise; shimmer/sky effects |

Band values in `frames.npz` are fractions of analyzed spectral power in `[0,1]`, ordered exactly as above.

## Dense frame arrays (`frames.npz`)

All first dimensions equal `frame_count`; timestamps are seconds from source start.

| Feature | Shape / units | Meaning | Normalization / likely use |
|---|---|---|---|
| `timestamps` | `(N,)`, seconds | center/start reference for each dense frame | raw; animation alignment |
| `mel` | `(N,64)`, non-negative log-energy | 64-bin log-mel spectral fingerprint | `log1p(power)`; material/texture state |
| `chroma` | `(N,12)`, proportion | pitch-class energy C…B | sums to ~1 when tonal; color/harmonic identity |
| `rms` | `(N,)`, linear amplitude | root-mean-square mono energy | raw; physical intensity |
| `db_rms` | `(N,)`, dBFS-like | `20*log10(max(rms,1e-12))` | raw, floor near -240 dB; readable loudness proxy, never LUFS |
| `peak` | `(N,)`, linear amplitude | maximum absolute sample | raw; flashes/transient ceiling |
| `energy_norm` | `(N,)`, `[0,1]` | visualization-friendly RMS | robust 5/95 percentile; scale/growth |
| `energy_slope` | `(N,)`, amplitude/frame | RMS first difference | raw signed; rising/falling motion |
| `bands` | `(N,6)`, proportion | power by frozen frequency bands | per-frame power fractions; district/material balance |
| `centroid_hz` | `(N,)`, Hz | spectral center of mass | raw; brightness/elevation |
| `bandwidth_hz` | `(N,)`, Hz | spectral spread around centroid | raw; spatial/detail spread |
| `rolloff_hz` | `(N,)`, Hz | frequency below which 85% spectral power lies | raw; brightness ceiling |
| `flatness` | `(N,)`, `[0,1]` | geometric/arithmetic spectral power ratio | raw bounded; noisy vs tonal texture |
| `spectral_flux` | `(N,)`, non-negative | positive change in normalized spectrum | raw; motion/change |
| `onset_strength` | `(N,)`, non-negative | transient novelty envelope | deterministic flux/energy combination; event intensity |
| `onset_event` | `(N,)`, 0/1 | local transient picked from onset envelope | binary; discrete effects |
| `chroma_change` | `(N,)`, `[0,1]` | cosine distance from previous chroma | bounded; harmonic transition |
| `harmonic_energy` | `(N,)`, non-negative | median-mask harmonic spectral energy | raw backend units; sustained geometry |
| `percussive_energy` | `(N,)`, non-negative | median-mask percussive spectral energy | raw backend units; pulses/traffic/events |
| `harmonic_ratio` | `(N,)`, `[0,1]` | harmonic share of H+P energy | bounded; sustained vs impulsive character |
| `percussive_ratio` | `(N,)`, `[0,1]` | percussive share of H+P energy | bounded; event density/kinetics |
| `left_rms` | `(N,)`, linear amplitude | left-channel RMS, mono mirrors mono | raw; stereo diagnostics |
| `right_rms` | `(N,)`, linear amplitude | right-channel RMS, mono mirrors mono | raw; stereo diagnostics |
| `pan` | `(N,)`, `[-1,1]` | `(R-L)/(R+L)` energy balance | -1 left, 0 center, +1 right; lateral placement |
| `mid_energy` | `(N,)`, squared amplitude | mid `(L+R)/2` energy | raw; center solidity |
| `side_energy` | `(N,)`, squared amplitude | side `(L-R)/2` energy | raw; width/activity |
| `stereo_width` | `(N,)`, `[0,1]` | side RMS / (mid RMS + side RMS) | bounded; road/skyline spread |

Dominant chroma is exposed sparsely in beat/bar/section summaries only when tonal concentration is meaningful; otherwise it is `null`.

## `telemetry.json`

Top-level keys:

- `schema_version`: exactly `"0.1"`.
- `source`: filename, SHA-256, source/canonical sample rate, channels, duration, codec/container metadata when available.
- `analysis`: full frozen config plus backend names/capabilities.
- `global`: BPM, true FFmpeg EBU R128 integrated LUFS/LRA when available, global energy/spectral/stereo summaries.
- `dense`: frame count, timeline Hz, NPZ filename and array names.
- `beats`: sparse beat objects.
- `bars`: four-beat structural units where possible.
- `sections`: abstract recurring structural passages.
- `normalization`: exact rules and percentile statistics used.
- `diagnostics`: warnings, capability fallbacks, confidence notes.

### Beat object

Each beat contains:

- `index`: zero-based integer.
- `time`: seconds.
- `interval`: seconds since previous beat; first beat uses estimated period.
- `strength`: `[0,1]`, robust-normalized local onset strength.
- `energy`, `bass`, `percussive`, `brightness`: `[0,1]` local summaries sampled near the beat. `brightness` is centroid divided by Nyquist and clamped.
- `dominant_chroma`: `0..11` (C=0) or `null`.

Beat timestamps are ordered and lie within source duration.

### Bar object

Bars are first-class future Song City units. A bar contains:

- `index`, `start`, `end`, `beat_indices`.
- `inferred`: boolean. The MVP fallback is `true`; no unsupported claim of real downbeat detection is made.
- `meter`: currently 4 when grouped as 4/4.
- `average_energy`, `peak_energy`: normalized `[0,1]`.
- `loudness_db_rms`: mean dB RMS, clearly not LUFS.
- `bass`, `mid`, `treble`: mean band proportions. `treble` summary combines treble+air.
- `brightness`: mean centroid/Nyquist in `[0,1]`.
- `percussiveness`: mean percussive ratio `[0,1]`.
- `onset_density_hz`: onset events per second.
- `dominant_chroma`: `0..11` or `null`.
- `stereo_width`: mean `[0,1]`.
- `energy_trend`: signed change across the bar in normalized energy.
- `novelty`: structural distance from the previous bar, `[0,1]` after bounded distance mapping.

Likely Song City use: one bar can map to one city block/parcel whose scale, material, lighting, motion, lateral spread, and transition treatment are driven by these values.

### Section object

Sections are abstract and never named verse/chorus/etc. Fields:

- `index`, `label`, `start`, `end`, `bar_indices`.
- `label`: recurring identity `A`, `B`, `C`, …; repeated passages reuse a label only when feature similarity crosses the frozen threshold.
- `novelty`: boundary novelty entering the section.
- `character`: averages for energy, bass, brightness, percussiveness, stereo width, and dominant chroma.
- `similarity_to_first_same_label`: `[0,1]` when a previous same-label passage exists, else `null`.

Likely Song City use: districts/neighborhood archetypes, repeated architectural motifs, major transition gates, route chapters.

## `report.json`

Compact acceptance/evidence artifact containing duration, BPM, integrated LUFS/LRA when available, beat/bar/section/onset counts, strongest/quietest regions, strongest bass, brightest region, widest stereo, largest transition, variation metrics, runtime, output size, warnings, and deterministic payload hashes. Runtime is observational and is intentionally excluded from duplicate-run byte-determinism claims.

## Compatibility rule

Schema 0.1 feature meanings, units, ranges, ordering, and normalization semantics may not change silently. A semantic change requires a schema-version change and updated golden summaries.
