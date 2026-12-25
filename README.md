# Daily Calculus

A widget for [Grimoire](https://github.com/grimoire-notes) (Kindle Scribe notebooks) with a derivative, an integral and a limit to solve every day, over the page you are writing on. Pick the topic and the level (easy, medium, hard), work on the notebook, then open the hint, the answer or the worked solution. It works offline. Written in Rust, compiled to WebAssembly. Requires Grimoire 2.3.0 or later.

## Install

- In Grimoire's Package Store, use the repository button (Developer mode) and enter `badruk/grimoire-daily-calculus`; or
- in a notebook, open Widgets, then Manage widgets, then Install from repository, and enter `badruk/grimoire-daily-calculus`.

## How it works

- 3,285 problems, all different: 365 for each topic and level. Each list gives one problem a day in a fixed order, so nothing comes back for a year. The day changes at midnight UTC.
- **<** and **>** go to the day before and the day after, up to a year away; a tap on the date comes back to today.
- **Language** (setting): English or Italiano, for the buttons. The problems are in English.
- `log` is the natural logarithm, as in the books.

## Source and licences

365 of the problems come from the CLP-1 and CLP-2 Calculus exercise books by Joel Feldman, Andrew Rechnitzer and Elyse Yeager, under **CC BY-NC-SA 4.0** (no commercial use): see `LICENSE-CONTENT.md` for the changes made. The other 2,920 are this widget's own, written by `tools/generate.py` from 96 kinds of exercise with different numbers and functions; it checks each result numerically. The line under the date says which is which. The levels are this widget's. The code is under the MIT licence, `LICENSE`. Not affiliated with the authors, nor with dailyintegral.com.

## Build from source

You need Rust with the `wasm32-unknown-unknown` target.

```
make package   # builds daily-calculus.bin and updates package.yaml
make test      # unit tests, and the built module's instruction budget for every problem
make problems  # writes data/problems.txt again (downloads CLP; needs Python with mpmath)
make recheck   # reads the finished problems again and checks every answer (mpmath)
make headless  # runs the widget in Grimoire's headless runner (GRIMOIRE_SRC)
```

---

# Daily Calculus (italiano)

Un widget per [Grimoire](https://github.com/grimoire-notes) (quaderni di Kindle Scribe) con una derivata, un integrale e un limite al giorno, sopra la pagina su cui scrivi. Scegli argomento e livello (facile, medio, difficile), risolvi sul quaderno, poi apri l'aiuto, la risposta o la soluzione svolta. Funziona senza rete. Richiede Grimoire 2.3.0 o successivo.

## Installazione

- Nel Package Store di Grimoire usa il pulsante del repository (Developer mode) e inserisci `badruk/grimoire-daily-calculus`; oppure
- in un quaderno apri Widget, poi Manage widgets, poi Install from repository, e inserisci `badruk/grimoire-daily-calculus`.

## Come funziona

- 3.285 problemi, tutti diversi: 365 per ogni argomento e livello. Ogni elenco dà un problema al giorno in un ordine fisso, quindi per un anno non si ripete niente. Il giorno cambia a mezzanotte UTC.
- **<** e **>** passano al giorno prima e al giorno dopo, fino a un anno; un tocco sulla data torna a oggi.
- **Language** (impostazione): English o Italiano, per i pulsanti. I problemi sono in inglese.
- `log` è il logaritmo naturale, come nei libri.

## Fonte e licenze

365 problemi vengono dagli eserciziari CLP-1 e CLP-2 Calculus di Joel Feldman, Andrew Rechnitzer ed Elyse Yeager, con licenza **CC BY-NC-SA 4.0** (niente uso commerciale): le modifiche sono in `LICENSE-CONTENT.md`. Gli altri 2.920 sono di questo widget, scritti da `tools/generate.py` a partire da 96 tipi di esercizio con numeri e funzioni diversi; ogni risultato è controllato numericamente. La riga sotto la data dice da dove viene il problema. I livelli sono di questo widget. Il codice è MIT, `LICENSE`. Nessuna affiliazione con gli autori né con dailyintegral.com.
