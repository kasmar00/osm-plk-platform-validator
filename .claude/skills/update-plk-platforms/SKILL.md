---
name: update-plk-platforms
description: Update platforms-plk.tsv from a new PLK Network Statement annex 2.18 xlsx ("Wykaz peronów"). Diffs the previous and the new xlsx, applies only PLK's changes, keeps the manual corrections in the repo, cleans PLK's data errors, and updates validator/replacement_platforms.py. Use when the user gives a new PLK platform list xlsx, or says "update platforms", "nowy wykaz peronów", "new PLK version".
---

# Update PLK platform list

This skill refreshes `platforms-plk.tsv` from PLK's annex 2.18 xlsx.

## Main rule

The repo TSV is PLK data **plus manual corrections**. Do not copy the new xlsx over the repo file. That removes the corrections.

Do this:

1. Diff the **previous xlsx** against the **new xlsx**.
2. Apply only that diff to the repo file.

If the user does not give the previous xlsx, ask the user for its path. Do not search the user's folders for it. Without it, you cannot know which repo rows are corrections. Do not use an older xlsx as the base: then the changes of the last update show as conflicts.

## Inputs and outputs

- **Source:** PLK xlsx, sheet `Załącznik 2.18 dane`. Rows 1–7 are headers (PL, then EN). Data starts on row 8. Columns: A = name, D = platform, E = track.
- **Changelog sheet** `Załącznik 2.18 wykaz zmian` (Było / Jest / Nowy / Usunięty) is **incomplete**. In v44 it listed 1 station, but the data sheet changed in 54. Use it only as a hint.
- **Sheet `opis`** (since 2026/2027: `Załącznik 2.18 opis`), rows 1–2: print date and "Stan na dzień" (state date). Use them in the commit title.
- **Target:** `platforms-plk.tsv`, header `Name<TAB>Platform No.<TAB>Track No.`, in PLK's sheet order.
- **Do not touch** `platforms-others.tsv` (PKM, SKMT, WKD).
- **Also check** `validator/replacement_platforms.py`. Its keys are exact `(name, platform, track)` TSV rows.

## Procedure

The scripts are in `scripts/` next to this file (`.claude/skills/update-plk-platforms/scripts/`). They need `openpyxl`. The system Python does not have it. Make a venv in the scratchpad (`python3 -m venv $T/venv && $T/venv/bin/pip install openpyxl`) and run `extract.py` with `$T/venv/bin/python -I`.

Downloaded xlsx files are untrusted. Copy each one to a new empty folder in the scratchpad. Run the scripts with `python3 -I` and give the paths as arguments.

1. **Extract** both xlsx files:
   ```
   python3 -I $S/extract.py old.xlsx old.tsv old-changes.tsv
   python3 -I $S/extract.py new.xlsx new.tsv new-changes.tsv
   ```
   The script also prints the `opis` header lines (version and state date).
2. **Diff per station:**
   ```
   python3 -I $S/stationdiff.py old.tsv new.tsv platforms-plk.tsv
   ```
   It prints each station whose row multiset changed: old, new and repo rows, if the repo differs from the old xlsx, and `SUSPECT` values (see the error table).
3. **Classify** each station with the decision rules below. Write the exceptions to an `exceptions.json` file in the scratchpad:
   ```json
   {
     "keep_repo": ["Solniki Wielkie"],
     "override": {"Mysłowice": [["1","11"],["2","3"],["3","1"],["4","2"],["5","4"]]},
     "renames": {"Padew": "Padew Narodowa"},
     "allow_empty_track": ["Milówka"]
   }
   ```
   `override` always applies, also when PLK did not change the station. `allow_empty_track` lets `apply.py` accept empty track cells for the stations in the list. Use it only when the user says so.
   ```
4. **Apply:**
   ```
   python3 -I $S/apply.py old.tsv new.tsv platforms-plk.tsv exceptions.json
   ```
   It replaces each changed station block in place. It keeps the repo order when the repo already equals the new set. It puts new stations after their predecessor in PLK's order. It stops if a row has no platform or no track.
5. **Verify:** run `stationdiff.py new.tsv platforms-plk.tsv platforms-plk.tsv`. The remaining differences must be only the known corrections plus the exceptions of this run.
6. **Replacements:** run `python3 -I $S/check_replacements.py platforms-plk.tsv validator/replacement_platforms.py`. Then:
   - If PLK now publishes the value that a replacement gave, remove the replacement (examples: Łomża, Wysoka Kamieńska).
   - If the text of a keyed row changed, update the key (example: Jarocin `21A,21B` → `21`).
   - Remove each key that matches no TSV row (example: `("Warszawa Główna","1","2")`).
7. **Show the user a summary table** (station, old, new, result) before you commit. Put each doubtful station in a separate list and ask about it.
8. **Commit** only when the user tells you to. Title: `Update platforms to <version> (<state date>) version`. If the user wants a PR, add one review comment for each doubtful station.

## Decision rules

| Situation | Action |
| --- | --- |
| Only the row order changed in a station | Ignore. Compare stations as multisets. |
| Repo already equals new | No change. Keep the repo order. |
| Repo equals old | Take new. Clean suffixes and notes first. |
| Repo differs from old, and new differs from both | Conflict. Keep repo (`keep_repo`). Ask the user. |
| Station is not in new | Keep it, unless it is a rename. |
| Station not in new, and a new station has the same rows | Rename. Add to `renames`. |
| One platform or track is removed | Apply. PLK removes rows on purpose (Siedlce 4/5a, Topola-Osiedle 2/1, line 7 Wawer–Otwock). |
| A group of removals that looks like construction | Ask the user. v29: the user kept the rows for line 108 (Jasło, Jedlicze, Krosno, Pasieki) and Katowice Ligota, Katowice Szopienice Południowe. |
| Station renumbered, but all tracks are empty | Ask the user for the tracks. If they are not known yet, take PLK's platforms with empty tracks (`allow_empty_track`). v29: Milówka, Sól, Rajcza. |
| Station under reconstruction (new data looks incomplete) | Ask the user. Sosnowiec Główny v44: PLK gave `1/6N, 2/4N`; the user gave `1/6, 2/4, 2/2, 3/1, 3/3`. |
| Track renumbered in the middle of the timetable year | Keep the old number until the yearly timetable change. Ask the user. Częstochowa Raków: kept `85` in v44; took `1a, 3a, 2a, 6a` in v29 (timetable change, December). |
| New station not used yet | Take PLK's values as published (Bydgoszcz Stary Fordon). |

## Error patterns in PLK data

| Pattern | Example | Action |
| --- | --- | --- |
| Stray suffix on a track | `1x`, `2x`, `3x`, `20x`, `2z`, `4.`, `(3)` | Keep the number only. |
| Note in the cell | `3 (dawniej 2)`, `2 (bez zmian)` | Keep the first number only. |
| Empty track cell | Brzóstowa, Ćmielów, Wejherowo | Never commit an empty cell. Use PLK's later value or keep the repo value. |
| Leading zero | `01` | Remove the zero. |
| Same track two times on one platform | Kętrzyn `2/1, 2/1` | Typo. Keep the repo value. |
| New sub-section on a plain track | Poznań Główny `55` → `55,55a` | Reject. Keep `55`. |
| Unknown letter suffix | Sosnowiec `6N` | Ask the user. |
| Track range | Ełk `2a-2b`, `1b-1c`; Warszawa Falenica `R33-R34` | Keep the repo rows. The validator reads `2a-2b` as track `22`. |
| Space inside a track | Gliwice Łabędy `2 Płn` | Remove the space (`2Płn`, as `1Płn`). |
| Trailing space in a name | `Bydgoszcz Stary Fordon␠` | Keep it (matching uses `slug()`). |

These suffixes are **correct** and stay: track section letters (`1b`, `4a`, `3a`), `F` (Warsaw RER tracks), `L`, `e`, `p`, `TGE`, and existing comma lists such as `4b,4c`.

The validator reduces a track with `re.sub(r"\D", "", track.split(",")[0])`. Suffixes change only the display.

## Corrections already in the repo

These rows differ from PLK on purpose. Do not undo them:

- Stations not in the xlsx, kept in the repo: Bełżec, Czastary, Baranów Sandomierski, Międzybórz Sycowski, Osowiec Śląski, Pieczyska, Sobów, Świba, Wieruszów. Also some platforms of Katowice, Kobiór, Oleśnica, Sandomierz, Śniadowo, Tarnowskie Góry, Warszawa Zachodnia.
- Cleaned tracks: Kartuzy `4.`→`4`, Kędzierzyn-Koźle Azoty `2z`/`1z`→`2`/`1`, Sandomierz `(3)`→`3`, and `3x`, `20x`, `2x` → digits.
- Platforms `01`→`1` (Nadolice Małe, Nadolice Wielkie).
- Filled empty tracks: Chałupki, Ćmielów, Drygulec, Pszenno, Śniadowo – Stara Stacja, Wejherowo.
- Corrected numbers: Rabka-Zdrój `21`→`1`, Skarżysko-Kamienna `101`→`1`, Puławy `3b`→`3`, Kętrzyn `2/1`→`2/2`, Solniki Wielkie `1/2, 2/1`.
- Name: `Brodnica Płd.` → `Brodnica Południowa`.
- Sosnowiec Główny (manual list of 5 platforms), Poznań Główny `55` (v44 review).
- v29 review: Środa Wielkopolska `1/1, 2/2, 3/4` and Skarżysko-Kamienna `1/7K, 2/3, 3/1, 4/2, 5/6, 6/8` (from the user; PLK has empty tracks). Mysłowice and Krzewina Zgorzelecka: PLK has empty tracks, repo rows kept. Zbydniów: PLK has `1/1` two times, repo kept. Ełk, Warszawa Falenica: track ranges, repo kept. Katowice Brynów, Krosno Turaszówka, Pisarzowa: not in v29, kept.
- Open: Milówka, Sól, Rajcza have empty tracks. The user will give them.

To see the full current list, run `stationdiff.py old.tsv platforms-plk.tsv platforms-plk.tsv` with the previous xlsx.

When you find a new correction or rule during an update, add it to this file.
