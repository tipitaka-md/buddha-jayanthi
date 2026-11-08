# Buddha Jayanthi Tipiṭaka & Aṭṭhakathā (Markdown)

This repository contains the complete **Buddha Jayanthi Tripitaka (BJT)** and **Aṭṭhakathā (Commentaries)** from Sri Lanka, converted to Markdown in **IAST Pali Roman** script.

The source text is the digital proofread edition maintained by [pathnirvana/tipitaka.lk](https://github.com/pathnirvana/tipitaka.lk), derived from the original 57-volume Buddha Jayanthi Pali Tripitaka publication.

---

## Script & Transliteration

The Pāḷi text was converted from the Sinhala script to standard Roman script (IAST - International Alphabet of Sanskrit Transliteration for Pāḷi) using [Aksharamukha](https://www.aksharamukha.com/python).

* **Source Script:** Sinhala (`Sinhala`)
* **Target Script:** IAST Pali (`IASTPali`)
* **Pre-options:** `SinhalaPali` (properly maps Sinhala short *e* and *o* to classical Pāḷi vowels)
* **Post-options:** `capitalizeSentence` (sentence, heading, and verse line capitalization)
* **Standard Diacritics:** `ā`, `ī`, `ū`, `ṭ`, `ḍ`, `ṇ`, `ḷ`, `ñ`, `ṅ`, `ṃ`

---

## Corpus & Directory Structure

All 285 JSON text files (covering **28,967 printed BJT pages** and **237,630 entries**) are organized hierarchically by collection and nikāya:

```text
.
├── vinaya/                   # Vinaya Piṭaka (24 files)
│   ├── vp-prj*.md            # Pārājikapāḷi
│   ├── vp-pct*.md            # Pācittiyapāḷi
│   ├── vp-mv*.md             # Mahāvaggapāḷi
│   ├── vp-cv*.md             # Cūḷavaggapāḷi
│   └── vp-pv*.md             # Parivārapāḷi
│
├── sutta/                    # Sutta Piṭaka
│   ├── dn/                   # Dīgha Nikāya (11 files: Sīlakkhandha-, Mahā-, Pāthikavagga)
│   ├── mn/                   # Majjhima Nikāya (15 files: Mūla-, Majjhima-, Upari-paṇṇāsa)
│   ├── sn/                   # Saṁyutta Nikāya (23 files: Sagātha-, Nidāna-, Khandha-, Saḷāyatana-, Mahā-vagga)
│   ├── an/                   # Aṅguttara Nikāya (28 files: Ekaka- through Ekādasaka-nipāta)
│   └── kn/                   # Khuddaka Nikāya (51 files: Khp, Dhp, Ud, Iti, Snp, Vv, Pv, Thag, Thig, Jāt, etc.)
│
├── abhidhamma/               # Abhidhamma Piṭaka (38 files)
│   ├── ap-dhs*.md            # Dhammasaṅgaṇī
│   ├── ap-vbh*.md            # Vibhaṅga
│   ├── ap-dhk*.md            # Dhātukathā
│   ├── ap-pug*.md            # Puggalapaññatti
│   ├── ap-kvu*.md            # Kathāvatthu
│   ├── ap-yam*.md            # Yamaka
│   └── ap-pat*.md            # Paṭṭhāna
│
├── atthakatha/               # Aṭṭhakathā (Commentaries)
│   ├── vinaya/               # Vinaya Aṭṭhakathā (Samantapāsādikā, 7 files)
│   ├── dn/                   # Dīgha Nikāya Aṭṭhakathā (Sumaṅgalavilāsinī, 5 files)
│   ├── mn/                   # Majjhima Nikāya Aṭṭhakathā (Papañcasūdanī, 7 files)
│   ├── sn/                   # Saṁyutta Nikāya Aṭṭhakathā (Sāratthappakāsinī, 6 files)
│   ├── an/                   # Aṅguttara Nikāya Aṭṭhakathā (Manorathapūraṇī, 13 files)
│   ├── kn/                   # Khuddaka Nikāya Aṭṭhakathā (Paramatthajotikā, Dhammapada-aṭṭhakathā, Jātaka-aṭṭhakathā, etc., 46 files)
│   └── abhidhamma/           # Abhidhamma Aṭṭhakathā (Atthasālinī, Sammohavinodanī, Pañcappakaraṇa-aṭṭhakathā, 9 files)
│
├── anya/                     # Anya (Other texts, e.g. Visuddhimagga, 2 files)
│   ├── anya-vm.md
│   └── anya-vm-12.md
│
├── .github/workflows/
│   └── sync-upstream.yml     # Automated upstream sync GitHub Action
├── convert.py                # Deterministic conversion & sync script
├── requirements.txt          # Pip dependencies
└── README.md
```

---

## Document Formatting

* **Breadcrumb Navigation:** Every file begins with its hierarchical lineage (e.g. `Suttapiṭaka / Dīghanikāya / Sīlakkhandhavaggo`).
* **Page Anchors & Headers:** Printed BJT page boundaries are marked with HTML anchors (`<a id="page-2"></a>`) and section labels (`##### *[BJT Page 2]*`) for cross-referencing and direct linking.
* **Verses (Gāthās):** Formatted with trailing Markdown line breaks (`  \n`) to preserve stanza meter without artificial paragraph gaps.
* **Footnotes:** Page-scoped references (e.g. `[^p2-1]`, `[^p2-star]`) point to an aggregated, bidirectional `## Footnotes` section at the end of each document.
* **Inline Emphasis:** Preserves bold (`**...**`) and textual markers from the source edition.

---

## Running the Deterministic Converter

[`convert.py`](file:///Users/christie/Repositories/Pali/buddha-jayanthi/convert.py) is a standalone, deterministic script with PEP 723 metadata. It can sync upstream changes, cache file hashes (SHA-256) in `.cache/manifest.json`, and incrementally reprocess only changed files.

### 1. Sync and convert latest upstream changes
```bash
uv run convert.py --sync
```
*(Automatically fetches/pulls the latest `pathnirvana/tipitaka.lk:master`, compares SHA-256 hashes against the manifest, and updates only modified files).*

### 2. Convert from an existing local copy
```bash
uv run convert.py \
  --source /path/to/tipitaka.lk/public/static/text \
  --tree /path/to/tipitaka.lk/public/static/data/tree.json
```

### 3. Force rebuild all files
```bash
uv run convert.py --force
```

### Command Line Flags:
* `--sync`: Automatically clone or pull the latest master from the upstream repository.
* `--upstream-repo`: URL of the upstream git repo (default: `https://github.com/pathnirvana/tipitaka.lk.git`).
* `--upstream-dir`: Local storage directory for the upstream checkout (default: `.cache/tipitaka.lk`).
* `--source`: Custom path to text JSON directory.
* `--tree`: Custom path to `tree.json`.
* `--output`: Output directory for generated Markdown files (default: current directory `.`).
* `--target`: Transliteration script target (default: `IASTPali`; also supports `IPA`, `ISO`, etc.).
* `--force`: Force complete rebuild, bypassing SHA-256 cache.
* `--workers`: Parallel worker count (defaults to CPU count).
* `--limit`: Limit number of files to process (useful for testing).

---

## Continuous Sync (GitHub Actions)

A GitHub Actions workflow is provided at [`.github/workflows/sync-upstream.yml`](file:///Users/christie/Repositories/Pali/buddha-jayanthi/.github/workflows/sync-upstream.yml). It runs on a weekly schedule (and can be triggered manually via `workflow_dispatch`), runs `convert.py --sync`, and commits any changes when upstream proofreading edits are pushed.
