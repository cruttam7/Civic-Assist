# CivicAssist

[![CI](https://github.com/cruttam7/Civic-Assist/actions/workflows/ci.yml/badge.svg)](https://github.com/cruttam7/Civic-Assist/actions/workflows/ci.yml)

Say what's going on in your own words, like "I look after my mum full time and can't work", and it points you to
the right Australian government service.

![The question above, answered with Carer Payment and a link to the official page](docs/screenshot.png)

- Understands everyday phrases, not just official names
- Copes with spelling mistakes ("rent asistance", "centerlink")
- Says "I couldn't match that" instead of guessing
- Shows state services only to people in that state
- Runs on your own computer. The search uses no AI service and sends your question nowhere.

## Try it

Needs Python 3.11 or newer.

```bash
git clone https://github.com/cruttam7/Civic-Assist && cd Civic-Assist
pip install -e ".[app]"
streamlit run app.py
```

Or skip the web page: `python -m civicassist "rent went up and I'm struggling"`

## Version 1 against version 2

The first version (August 2025) worked in a demo but had never been measured. For version 2 I wrote 56
[test questions](eval/questions.csv) before changing anything, and scored both.

| | Version 1 | Version 2 |
| --- | ---: | ---: |
| Right service first | 24 of 48 | **48 of 48** |
| Right service in the top three | 36 of 48 | **48 of 48** |
| Stayed quiet on off-topic questions | 0 of 8 | **7 of 8** |

Version 1 answered "best pizza near me" with government payments. Version 2 still gets one wrong: "movie times
tonight" matches the "time" in "full time carer".

**Read these numbers with care.** The questions and the service phrases were written by the same author, so real
people's questions will score lower. Half of the questions were held back until the end, which helps a little.
The fair next step is questions collected from other people.

Run it yourself with `python eval/run.py`.

### What changed

- **The search.** Version 1 guessed a life event from loosely similar letters, and that guess beat everything else.
  Version 2 ranks every service directly and needs a minimum score to answer.
- **Out-of-date advice.** Version 1 listed Dad and Partner Pay, which has closed. Parental Leave Pay replaced it.
- **Postcodes.** Any 3 or 4 digit number used to be saved as your postcode, even a year or a dollar amount.
- **Size.** The old repository included 10,000 files of installed packages. Now it is about 20 files.

## How it works

1. Clean the sentence: drop filler words, trim endings, fix words that are nearly a known word.
2. Score each service with BM25, the classic search-engine formula, where rare words count for more.
3. Add a bonus when a whole everyday phrase appears, such as "made redundant".
4. Leave out services from other states, and anything below the minimum score.

| File | Job |
| --- | --- |
| [`services.csv`](civicassist/services.csv) | The services, with the phrases people use |
| [`search.py`](civicassist/search.py) | Scoring and ranking |
| [`text.py`](civicassist/text.py) | Words, endings and spelling |
| [`places.py`](civicassist/places.py) | States and postcodes |
| [`app.py`](app.py) | The web page |

To add a service, add a line to `services.csv`. The tests check that it is complete and links to a `.gov.au` site.

## Limits

- It knows 13 services. Centrelink alone has far more.
- It works in English only.
- It is a signpost, not advice: it can't tell you if you qualify, and rules change. Always check the official page.

## Development

```bash
pip install -e ".[app,dev]"
pytest && ruff check . && mypy
```

## About

A project by [Uttam Dhakal](https://github.com/cruttam7). Version 2 was written with Claude, an AI assistant.
Not connected with the Australian Government. [MIT licence](LICENSE)
