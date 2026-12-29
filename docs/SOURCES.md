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
