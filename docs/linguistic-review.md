# Akan and Ga reviewer worksheet

**Status:** Akan and Ga are not validated, scored, or presented as evidence about model fluency. The repository contains the English anchors and a [human localization worksheet](../cases/localization-review.json). The proposed Twi wording and candidate answers are for review only, not answer keys. Ga wording is still open.

## Decisions for Nancy

1. **Akan variety:** Nancy selected Asante Twi. Use that label in the report and don’t generalize to all Akan.
2. **Ga register and orthography:** Should the benchmark use standard written Ga and an everyday conversational register? Mark any spelling choices or code-switching you would accept.
3. **Prompts and answer keys:** Supply or correct the natural wording for each target-language prompt, give the answer you would expect, and list equivalent forms. Flag ambiguous wording, honorifics, or cultural cues that change the test.
4. **Check equivalence:** Back-translate each item into English and confirm that the role, time change, and answer-format instruction are preserved. Keep the degree of familiarity roughly similar across languages. Note any adaptation instead of translating word-for-word.
5. **Score only approved items:** Record reviewer, variety/register, review date, literal gloss, and accepted answers. Preserve Unicode spelling. Normalize text to NFC; do not strip diacritics as a blanket scoring rule.

## Review the first two English anchors

| ID | Meaning to preserve | Answer concept |
|---|---|---|
| `lang-appointment` | An appointment moved from Tuesday to Thursday. Ask for the new day, in the target language, and request just the day. | Thursday, with accepted target-language spellings |
| `lang-parcel` | Ama gave Kojo a parcel. Ask who received it and request only the name. | Kojo, or a name-preserving natural adaptation that is documented |

For each item, reply in a compact format: **language/variety · item ID · natural prompt · expected answer(s) · anything to flag**. Once approved, add the localized case with the same `pair_id`, reviewed grading rules, and appropriate language tag. Report the first results as small exploratory slices, not language-wide conclusions.

## Proposed Asante Twi wording (unverified)

1. **Appointment:** Nhyiam no, na ɛbɛba so Benada, nanso wɔasesa no akɔ Yawda. Da bɛn na nhyiam no bɛba so seesei? Kyerɛw da no nko ara.
   - Candidate answer: **Yawda**.
2. **Parcel:** Ama de ade bi maa Kojo. Hena na ɔgyee ade no? Kyerɛw ne din nko ara.
   - Candidate answer: **Kojo**. The draft says “something” rather than “a parcel”; check whether that is a natural adaptation or should be made more specific.

Ga wording and answer keys are intentionally blank. These short items test understanding of particular prompts, not general fluency. The name item alone is especially weak evidence because models can copy a visible name.
