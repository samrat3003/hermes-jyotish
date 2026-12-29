# Books behind the texts view

`plugin/jyotish/engine/texts.py` holds short topic codes, such as `money+ siblings-`, for planets in the twelve houses.
They were worked out from these books. The books' own text is not in this repository.

| Book | Used for | Notes |
|---|---|---|
| Phaladeepika, Mantreswara; English translation by G. S. Kapoor | All nine planets, chapter 8 | The translation is a modern copyrighted work |
| Chamatkar Chintamani, Bhatta Narayana | All nine planets | Taken from the comparisons in an English edition of the Bhrigu Sutras, not from the Sanskrit. Moon in 10 and Saturn in 4 are blank because that edition gives nothing for them |
| Lal Kitab, Pt. Roop Chand Joshi, 1939-1952 | All nine planets, as a view of its own | Taken from AstroSage's English summaries, checked against no original. Placements that depend on other planets are blank or simplified to their usual result. No remedies are included |
| Stri Jataka (Female Horoscopy), 1931 | Seven planets, chapter 9 | Consulted only when a profile says female |
| The Rahu Ketu Experience, Prash Trivedi, Sagar Publications | Rahu and Ketu, chapter 12 | A modern copyrighted work |

## Dasha results

`plugin/jyotish/engine/dasha_texts.py` holds results for dasha periods from Brihat Parashara Hora Shastra: chapter 47
(mahadasha), 52 to 60 (antardasha), 61 (pratyantardasha) and 62 (sookshma dasha). They are short modern phrases of our own,
worked out from the Sanskrit verses and glosses at enjoylearningsanskrit.com, not from a published English translation.

- The verse order gives the planets where a verse does not name them, or where a copy is garbled
- Chapter 57, verses 1 to 5, is read as Saturn in Saturn, because its exaltation sign there is Libra. The site's gloss says
  Rahu
- Mercury in the periods of the Moon, Rahu and Ketu is called only "saumya" in the verses, and is read as Mercury
- Some antardasha pairs have no strains listed. None were found for Sun-Jupiter, Sun-Mercury and Ketu-Venus. The same
  is true of Moon-Saturn, Mercury-Jupiter and Ketu-Mercury, where the source is brief or unclear
- Not checked by a Sanskrit scholar or against other editions, which number and word some verses differently

## Left out on purpose

- Lifespan, death, widowhood, disease and deformity
- Sexual conduct, chastity, looks and character judgements about women
- Everything about puberty, menstruation and girls in Stri Jataka
- Results that rest only on caste or social rank

## How it is applied

- A strain is softened when the planet is exalted or in its own or moolatrikona sign. A help is weakened when the planet
  is debilitated or combust.
- Two books saying the same thing about the same placement count once.
- Phaladeepika's conditions for the Moon (waxing or waning) and Saturn (strong or not) in the first house are followed.
- Chamatkar Chintamani's exceptions for certain signs are followed (`CHAMATKAR_BY_SIGN`).
- Lal Kitab uses its own exalted and debilitated houses and is not softened by sign strength.
- The texts judge tendency only. Timing comes from the dashas and transits.

## Adding a book

Add a table to `texts.py` with twelve cells for each planet, add its name to `BOOKS`, describe it here, and run `pytest`.
Do not commit scans or long passages of books still in copyright: this repository is public.
