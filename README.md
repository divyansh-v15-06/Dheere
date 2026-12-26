![धीरे, Dheere: one sentence climbs five steps from Hindi to English, with a student and his dog walking up](docs/banner.png)

# Dheere

**Live: https://dheere.onrender.com** (after a quiet spell, the first page can take a minute to wake)

**The same textbook, first in Hindi, then slowly in English.**

**They know the science. The page stopped speaking their language.** A student learns प्रतिरोध for years,
then a new book says *resistance*, and an idea they already understand looks new.

In rural India, 57.3% of 14 to 18 year olds could read simple English sentences, and 73.5% of those could say
what they meant: about 4 in 10 could do both ([ASER 2023](https://asercentre.org/wp-content/uploads/2022/12/ASER-2023-Main-Findings_Final-22.2.24-1.pdf),
page 10; the last figure is our multiplication). A Class 11 science book asks for much more.

A translation keeps them dependent, and a dictionary stops them at every line. Dheere keeps
their own textbook page and moves it from Hindi to English in five steps, as they are ready.

## What it does

- **Start from a Hindi book:** match each science word to its English name (घर्षण बल → frictional force), then
  move the same page from the book's own Hindi to exam English.
- **Slider:** every sentence has five levels, from spoken Hindi to the book's original English.
- **Tap a hard line:** only that line gets one level easier, and one tap brings it back.
- **एक step आगे:** reread a paragraph one level up, until it is the book's own English.
- **Tap a word:** its Hindi meaning appears and stays above that word on the English levels.
- **मेरा level बताओ:** a one-minute word check opens the page at a sensible level.
- **Answer aloud:** explain in Hindi or Hinglish and see your own answer in exam English.
- **याद है?:** five quick questions on words from the chapter. Words you tapped or missed return
  the next day, then after 3 and 7 days, inside the book's own line. They are kept in your browser only.
- **Progress:** counts the original lines a student says they read without help.

## Sarvam products used

| Product | Job |
|---|---|
| Document AI | Reads the textbook PDF |
| Sarvam 105B | Writes the levels; turns a spoken answer into exam English |
| Sarvam Prism | Gives the probability that each level keeps the original meaning |
| Saaras | Hears the student's mixed Hindi-English answer |
| Bulbul | Reads any line or word aloud |

A level is retried, then replaced, if a number, symbol or "not" is lost, if it is in the wrong language, or if
Prism finds the meaning changed or a claim added (score under 0.8).

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # put your Sarvam key in .env, never in the code
uvicorn app.main:app --reload
```

Open http://localhost:8000. The sample chapter works without a key; sound and answers need one.

Make a chapter from your own page:

```bash
python -m app.pipeline page.txt --id heat --title "Heat"
python -m app.pipeline book.pdf --id heat --title "Heat" --pages 3-6
python -m app.pipeline page-hi.txt --id gharshan --title "Friction" --title-hi "घर्षण" --hindi   # a Hindi book
```

Then open `http://localhost:8000/read.html?chapter=heat`. Publish only books whose licence allows it, and read the
terms first: some open books forbid use with AI. Show the source with `--credit "Book" "https://..." "CC BY-SA 4.0"`.

A lesson in your own words, with cards and interactive drawings, is one text file: see `data/lessons/electricity.txt` and `tools/open_lesson.py`.

Add `--extract page.md` to save the text read from a PDF, correct it, and run the pipeline on that file. Corrections
to the Hindi or English go in `data/corrections/<id>.json` and are kept every time the chapter is made again.

Tests: `python -m pytest`

## Put it online

The `Dockerfile` runs anywhere that gives a container about 512 MB of memory. A disk that survives a restart is better, but not
required. Run **one** copy only, and set:

| Variable | Example | Why |
|---|---|---|
| `SARVAM_API_KEY` | your key | Set it in the host's own settings, never in the repo |
| `DATA_DIR` | `/data` | Where the disk is mounted. Without it, uploaded books vanish on a restart |
| `MAX_UPLOAD_MB` | `40` | Biggest upload. 40 suits 512 MB of memory |
| `MAX_STORE_MB` | `400` | Stops visitors from filling a 500 MB disk |
| `KEEPS_FILES` | `no` | Only on a host without a lasting disk: the pages then tell students that a book can go at any time |
| `VISITOR_HEADER` | `x-real-ip` | The header in which the host puts the visitor's address. Without it, all visitors may share one limit |
| `DAILY_LIMIT`, `DAILY_TOTAL` | `40`, `600` | Paid requests a day, for one visitor and for everyone |

Chapters prepared in advance can go along privately. `python -m tools.pack` writes them to `private/prepared.txt`, which git ignores; give
that file to the host as a secret file named `prepared.txt`. They open only for a student who uploads the same PDF.
`python -m tools.stock <folder>` has Sarvam prepare the first pages of official books in advance, and `tools.pack` adds those pages too (it needs ffmpeg).

Try it on your computer first: `docker build -t dheere . && docker run --rm -p 8000:8000 --env-file .env dheere`

## Bring your own book

`library.html` is a shelf. A student adds a PDF, a zip or several PDFs of one
book (the way NCERT books download, up to 120 MB), or photos of up to 12 pages, and Dheere works on one small piece at a time:

| Step | What happens | Sarvam calls |
|---|---|---|
| Upload | Chapters come from the PDF's bookmarks, or its contents page. The student can correct them. | none, or a few |
| Open a chapter | Only its pages are read, five at a time in parallel. End exercises are set apart. | Document AI |
| Open a section | About 14 lines get their five levels. The next section is written while this one is read. | 105B, Prism |
| Exercises | Each question in Hindi and English. The student answers first, then sees feedback. | 105B, Saaras |

Each book has a secret link and its own folder in `.library/`, with its own cache, and is deleted after 7 days. Nothing a
student uploads joins the public samples or this repo. `DAILY_LIMIT` and `DAILY_TOTAL` in `.env` cap the paid requests.
Each page gets cards for questions, key ideas and activities. Prism adds one of
our interactive drawings only when it is at least 70% sure that it fits.
The code is in `app/library.py` and `app/dress.py`. Chapters over 45 pages must be split, and jobs run inside the one server process.

**Official textbooks are written once.** When a student's PDF is exactly an official file listed in `data/known.txt` (fingerprints only, no
text), its finished pages are kept in `.library/shared/`, without the student's names, for the next student with the same PDF. If two students
open the same page together, it is written once and both get it. Any other PDF is never shared. `python -m tools.known` makes the list.

Some chapters are prepared in advance and kept in a private database. A student who adds the same PDF gets those parts at
once; everything else is processed live by Sarvam. The database and the textbooks are not in this repo or on the public site.

## Limits today

- *Electricity at Home* and *Resistance* are our own lessons, not taken from a textbook. In *Newton's Laws of Motion*, Sarvam wrote every level. 88 of its
  lines were then edited with Claude, an AI assistant, and are listed in `data/corrections/newton.json`. A Hindi reader
  has not checked the whole page yet.
- Generated levels can still have a wrong word meaning or a stiff line. Someone should read them before a class does.
- For a Hindi book, the English is written by Sarvam, not taken from a published book. The page says so.
- Tables in a PDF are skipped. Pictures, headings and formulas are kept, but an equation inside a sentence can be misread.
- Learning gains have not been measured.

## Book used

*Newton's Laws of Motion* is adapted from [FHSST Physics](https://en.wikibooks.org/wiki/FHSST_Physics/Forces/Newton%27s_Laws_of_Motion)
on Wikibooks, by its contributors, under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). We used the first part,
joined one split sentence, and added four easier levels. `data/chapters/newton.json` and `data/corrections/newton.json` are under the same licence.

Fonts: Tiro Devanagari Hindi, Mukta and Kalam, under the SIL Open Font License.
