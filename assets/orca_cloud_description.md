**Purge less filament on the Creality K2 series with CFS.**

On the K2, the firmware purges at least about 150 mm through the chute on every color change, even when the prime tower has already cleaned the nozzle. K2 Purge replaces that with the amount from Orca's flushing table, subtracts what goes into the tower and, when it can, cuts early so the leftover filament ends up in infill or the tower. Fewer poops, less waste.

**Beta.** Tested on a K2 Pro with a complete 6-change print without errors. Early cuts, long chute purges and pause/resume are not tested yet.

**What you need**
- The `SmartPurge_K2.cfg` macro on the printer, from the same release (see the GitHub page).
- Prime tower on, and *Purge in prime tower* on (printer → Multimaterial).
- Add **K2 Purge** in the process profile: *Others → Slicing Pipeline Plugin*.
- Fixed slots: filament 1 = slot A, 2 = B, 3 = C, 4 = D.

**Safe by design:** it only touches K2 G-code with more than one filament, and it checks every change. If something does not match, Orca shows an error instead of exporting a bad file.

Based on ChromaSave by Luis Miguel Lara (deathstroke-co). AGPL-3.0. Not affiliated with Creality, OrcaSlicer or ChromaSave.

Source, macro and docs: https://github.com/NokoLiko/k2purge_plugin
