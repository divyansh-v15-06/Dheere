![धीरे, Dheere: one sentence climbs five steps from Hindi to English, with a student and his dog walking up](docs/banner.png)

# Dheere (धीरे)

**The same textbook page, first in Hindi, then slowly in English.**

**[Watch the demo (2½ min)](https://youtu.be/xHk0QasLcUA)** · **[Try it live](https://dheere.onrender.com)**, free and with no login (after a quiet spell, the first page can take a minute to wake)

Built for the Sarvam Year-End Hackathon 2026, *Read More Books* track.

| | |
|---|---|
| **For** | Students who learned science in Hindi and now have to read it in English |
| **What it does** | Moves one page from Hindi to the original English in five levels, and brings back the words they got stuck on |
| **Input** | A ready lesson, or the student's own PDF or photos |
| **Sarvam** | Document AI, Sarvam 105B, Prism, Saaras, Bulbul |
| **Stack** | Python, FastAPI, SQLite, plain HTML, CSS and JavaScript with no build step |

## The problem

**They know the science. The page stopped speaking their language.** A student learns प्रतिरोध for years,
then a new book says *resistance*, and an idea they already understand looks new.

In rural India, 57.3% of 14 to 18 year olds could read simple English sentences, and 73.5% of those could say
what they meant: about 4 in 10 could do both ([ASER 2023](https://asercentre.org/wp-content/uploads/2022/12/ASER-2023-Main-Findings_Final-22.2.24-1.pdf),
page 10; the last figure is our multiplication). A Class 11 science book asks for much more.

A translation keeps them dependent, and a dictionary stops them at every line. Dheere keeps
the page and moves it from Hindi to English in five steps, as they are ready.

## One sentence, five levels

From the open lesson on [acids and bases](https://dheere.onrender.com/read.html?chapter=acids):

| Level | What the student reads |
|---|---|
| **1** Hindi, technical terms in English | इसकी जगह हम indicator काम में लेते हैं, यानी ऐसा पदार्थ जो acid या base में अपना रंग बदल ले। |
| **2** Hindi, study words in English too | इसकी जगह हम indicator use करते हैं, यानी ऐसा substance जो acid या base में colour change करता है। |
| **3** Simple English, Hindi above hard words | We use an indicator (सूचक) instead. It is a substance (पदार्थ) that changes colour in an acid or a base. |
| **4** Simple English | We use an indicator instead. It is a substance that changes colour in an acid or a base. |
| **5** The original | Instead, we use an indicator, a substance that changes colour in an acid or a base. |

## Try it in two minutes

<img src="docs/demo.gif" alt="Soap turns a turmeric stain red, then the ruler moves the same page from Hindi to English" width="300" align="right">

1. Open [हल्दी का दाग़ लाल क्यों हुआ?](https://dheere.onrender.com/read.html?chapter=acids) and tap **साबुन** in the drawing.
2. Drag the yellow ruler from हिंदी to English. The lines, the cards and the drawing's labels all change.
3. Tap a line that feels hard. Only that line gets easier.
4. At the end, explain the answer aloud in Hinglish and see it in exam English.
5. Then add your own PDF or a photo of a page on [the shelf](https://dheere.onrender.com/library.html).

Seven Class 10 Science lessons are open to everyone. We wrote them in our own words, so they need no PDF:

| Lesson | Topic |
|---|---|
| [बारिश में छूटी साइकिल](https://dheere.onrender.com/read.html?chapter=reactions) | Chemical reactions |
| [हल्दी का दाग़ लाल क्यों हुआ?](https://dheere.onrender.com/read.html?chapter=acids) | Acids, bases and salts |
| [तुम सोते हो, तो कौन जागता है?](https://dheere.onrender.com/read.html?chapter=life) | Life processes |
| [चम्मच में उल्टा चेहरा](https://dheere.onrender.com/read.html?chapter=light) | Light |
| [मीना को board नहीं दिखता](https://dheere.onrender.com/read.html?chapter=eye) | The human eye |
| [घर की बिजली](https://dheere.onrender.com/read.html?chapter=electricity) | Electricity |
| [पंखा घूमता कैसे है?](https://dheere.onrender.com/read.html?chapter=magnet) | Magnetic effects of current |

The same bridge also works for people who already know their job but not the English around it. The **काम की English**
shelf has three short pages, also in our own words:

| Page | For |
|---|---|
| [Machine के पास लगा notice](https://dheere.onrender.com/read.html?chapter=safety) | A safety notice in a workshop |
| [Sign करने से पहले पढ़ लो](https://dheere.onrender.com/read.html?chapter=letter) | A job letter: probation, notice period, leave |
| [वो message, जो तुम लिखकर मिटा देते हो](https://dheere.onrender.com/read.html?chapter=message) | Asking a manager for leave, reporting a problem |

<br clear="right">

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
- **मेरा सफ़र:** a page that shows where you started, how far towards English you read now, and
  which words you know. It is kept only in your own browser.
- **Progress:** counts the original lines a student says they read without help.

## Why not just use a translator or ChatGPT?

Both are useful, and for a quick translation they are the better choice. Dheere has a different goal: needing it less over time.

| | A translator | Dheere |
|---|---|---|
| **Goal** | Understand this page | Read the next page with less help |
| **What you see** | One language or the other | Five levels in between, on one ruler |
| **Science words** | Often translated too | In English from the first level, as in the exam |
| **One hard line** | Translate it separately | Tap it: only that line gets easier |
| **Next time** | Translate again | Words you got stuck on come back after 1, 3 and 7 days |
| **Meaning** | You trust the result | On uploaded pages, Prism scores each rewritten line, and weak ones are redone or replaced |

ChatGPT can simplify a page too, if a student knows what to ask each time. Here the levels, checks and word practice are built in.
Dheere only goes from Hindi to English today, and we have not measured learning.

## Sarvam products used, and where

Every call to Sarvam is in [`app/sarvam.py`](app/sarvam.py).

| Product | Job | Function |
|---|---|---|
| **Document AI** (Parse) | Reads each page of the student's PDF or photo into Markdown | `read_pdf` |
| **Sarvam 105B** | Writes the levels of an uploaded page; turns a spoken answer into exam English | `chat_json` |
| **Sarvam Prism** | Scores whether a rewritten line kept its meaning; picks a drawing that fits the page | `same_meaning`, `choose` |
| **Saaras** | Hears the student's mixed Hindi-English answer | `listen` |
| **Bulbul** | Reads any line or word aloud | `speak` |

The ready lessons were prepared in advance. Pages a student uploads are written live by Sarvam, except official pages that are already prepared.

## How an uploaded page is made

```mermaid
flowchart LR
  A[One page of a PDF] --> B[Document AI<br>Markdown]
  B --> C[Sarvam 105B<br>levels as JSON]
  C --> D[Rules<br>numbers, symbols, not, script]
  D --> E[Prism<br>is the meaning the same?]
  E -->|0.8 or more| F[The student reads it]
  E -->|lower| G[Written again,<br>or replaced]
  G --> F
```

1. **Document AI** reads one page. The next page is prepared while the student reads.
2. **Sarvam 105B** writes the levels line by line as JSON.
3. **Rules** in [`app/checks.py`](app/checks.py) look for lost numbers, symbols, "not" and science terms, and for mixed scripts.
4. **Prism** answers three yes/no questions about each version: same facts, nothing added, good grammar.
   A line that scores below 0.8, or has poor grammar, is written again or replaced.

To stay fast and spend little:

- **One queue for Sarvam calls:** a token bucket keeps to the rate limit, and the page on screen goes before background pages.
- **No repeat payments:** replies are cached under a SHA-256 of the request. Voice recordings are never cached.
- **Same official PDF, same pages:** a file's fingerprint finds pages that are already written.

## Find your way around the code

| To check | Look at |
|---|---|
| Every Sarvam call, the cache and the rate limit | `app/sarvam.py` |
| How levels are written, checked and replaced | `app/pipeline.py`, `app/prompts.py`, `app/checks.py` |
| Uploads: chapters, pages and exercises | `app/library.py` |
| Sharing pages of the same official PDF | `app/shared.py`, `app/store.py` |
| Choosing cards and drawings for a page | `app/dress.py` |
| The web API and daily limits | `app/main.py` |
| The reader, shelf and मेरा सफ़र | `static/app.js`, `static/library.js`, `static/safar.js` |
| The interactive drawings | `static/drawings*.js` |
| The ready lessons, as text and as data | `data/lessons/`, `data/chapters/` |
| Tests | `tests/` |

## Run it

Tested with Python 3.14.

```bash
git clone https://github.com/divyansh-v15-06/Dheere.git && cd Dheere
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # put your Sarvam key in .env, never in the code
uvicorn app.main:app --reload
```

Open http://localhost:8000. The open lessons work without a key; sound, answers and uploads need one.

Run the tests with `python -m pytest`. They need no key and use no Sarvam credits.

<details>
<summary><b>Make a chapter from your own page</b></summary>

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

</details>

## Bring your own book

`library.html` is a shelf. A student adds a PDF, a zip or several PDFs of one
book (the way NCERT books download, up to 120 MB on your own computer, 20 MB on the live site), or photos of up to 12 pages, and Dheere works on one small piece at a time:

| Step | What happens | Sarvam calls |
|---|---|---|
| Upload | Chapters come from the PDF's bookmarks, or its contents page. The student can correct them. | none, or a few |
| Open a chapter | Its pages appear as tiles. Nothing is read yet except the page on screen and its neighbours. | none |
| Open a page | The book's own words appear first, then their five levels. The next page is prepared while this one is read. | Document AI, 105B, Prism |
| Exercises | Questions stay with their page, in Hindi and English. The student answers first, then sees feedback. | 105B, Saaras |

Each book has a secret link and its own folder in `.library/`, with its own cache, and is deleted after 7 days. Nothing a
student uploads joins the public samples or this repo. `DAILY_LIMIT` and `DAILY_TOTAL` in `.env` cap the paid requests.
Each page gets cards for questions, key ideas and activities. Prism adds one of
our interactive drawings only when it is at least 70% sure that it fits.
The code is in `app/library.py` and `app/dress.py`. Chapters over 45 pages must be split, and jobs run inside the one server process.

**Official textbooks are written once.** When a student's PDF is exactly an official file listed in `data/known.txt` (fingerprints only, no
text), its finished pages are kept in `.library/shared/`, without the student's names, for the next student with the same PDF. If two students
open the same page together, it is written once and both get it. Any other PDF is never shared. `python -m tools.known` makes the list.

Some chapters are prepared in advance and kept in a private database. A student who adds the same PDF gets those parts at
once; everything else is processed live by Sarvam. The database and the textbooks are not in this repo, and the site never lists their text.

<details>
<summary><b>Put it online</b></summary>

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

Chapters prepared in advance can go along privately. `python -m tools.pack` writes them to `private/prepared.txt` and
`private/prepared-2.txt`, which git ignores; give both to the host as secret files with the same names. They open only for a student who uploads the same PDF.
`python -m tools.stock <folder>` has Sarvam prepare the first pages of official books in advance, and `tools.pack` adds those pages too (it needs ffmpeg).

Try it on your computer first: `docker build -t dheere . && docker run --rm -p 8000:8000 --env-file .env dheere`

</details>

## Limits today

- The Class 10 lessons above and *Resistance* are our own, not taken from a textbook. In *Newton's Laws of Motion*, Sarvam wrote every level. 88 of its
  lines were then edited with Claude, an AI assistant, and are listed in `data/corrections/newton.json`. A Hindi reader
  has not checked the whole page yet.
- Two students who open *different* new pages at once share one Sarvam rate limit, so each waits longer.
- Generated levels can still have a wrong word meaning or a stiff line. Someone should read them before a class does.
- For a Hindi book, the English is written by Sarvam, not taken from a published book. The page says so.
- Tables in a PDF are skipped. Pictures, headings and formulas are kept, but an equation inside a sentence can be misread.
- Learning gains have not been measured.

## Book used

*Newton's Laws of Motion* is adapted from [FHSST Physics](https://en.wikibooks.org/wiki/FHSST_Physics/Forces/Newton%27s_Laws_of_Motion)
on Wikibooks, by its contributors, under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). We used the first part,
joined one split sentence, and added four easier levels. `data/chapters/newton.json` and `data/corrections/newton.json` are under the same licence.

Fonts: Tiro Devanagari Hindi, Mukta and Kalam, under the SIL Open Font License.
