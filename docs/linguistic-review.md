# Localization protocol: Asante Twi and Ga

The English suite contains reference items for localization. The [worksheet](../cases/localization-review.json) is separate from the scored suite. Asante Twi (Akan) has draft wording and candidate answers awaiting review. Ga has no reviewed or candidate wording. Neither language has been run or scored.

| Anchor | Meaning to preserve | Answer concept |
|---|---|---|
| `lang-appointment` | An appointment moved from Tuesday to Thursday. Ask for the new day and require only the day in the target language. | Thursday |
| `lang-parcel` | Ama gave Kojo a parcel. Ask who received it and require only the name. | Kojo, or the corresponding recipient in a documented adaptation |

## Approval protocol

1. Record the variety and register. Label Asante Twi explicitly; do not generalize to all Akan. Confirm the written register and orthography for Ga.
2. Have a fluent reviewer check naturalness, ambiguity, answerability, and whether the formatting instruction still makes sense. Back-translate the prompt and record any change in meaning. The current Asante Twi parcel draft says “something” rather than “a parcel”; this needs a decision before it can count as a matched item.
3. Record the reviewer, review date, approved prompt, expected answer, and acceptable variants. Decide in advance whether specific spellings or code-switching are acceptable. Preserve diacritics rather than treating them as interchangeable.
4. Add a reviewed item to the scored suite with its language tag, shared `pair_id`, approved rubric, and `review_status: "approved"`. Keep the English anchor unchanged. Do not report an item whose key or wording is still pending.
5. Report scores by tested task and variety. Two comprehension items can flag local errors; they cannot establish general fluency. The recipient item is especially limited because the correct name appears in the prompt.
