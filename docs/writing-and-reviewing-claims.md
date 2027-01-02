# Writing and reviewing claims

A ledger can pass every automatic check although a source does not fully support its claim. The checks confirm that a quote exists, not that the claim says no more than the source does. Two things often go wrong:

- The claim is too broad, and some of its records support only a part of it.
- The quote is accurate but incomplete. A condition or an exception stands elsewhere in the source.

This guide gives advice on both. It is not part of the schema: a ledger that does not follow it is still valid. [Checking a ledger](checking-a-ledger.md) describes the checks.

## Writing claims

- **State one thing per claim**, preferably in one clause. This is advice for the ledger, not for your sentences. A sentence in the text can hold several claims, each with its own `claim_id` and an anchor on its part of the sentence.
- **Use `supports` only when the passage backs the whole claim.** If it backs a part, mark the record `partially_supports` and name the missing part in the `justification`. Often a narrower claim is better.
- **Keep the qualifiers.** If the source limits a finding to a group, a condition or a method, the claim says so too.
- **Read before you write.** Write or revise a claim after reading the passage in its section, not from the quote alone.
- **Cite next to what the source backs.** In the text, a citation lists only the sources that back that sentence or clause.
- **Record your own conclusions as your own.** A conclusion that no source states, and no analysis result or code shows, is a separate claim with [`evidence_type: inference`](fields.md#inferences-v070).

An invented example of a claim that is too broad:

> Method A reduces error and is robust to outliers (Smith, 2019; Jones, 2020).

Each source backs only one half. Two narrower claims show which:

> Method A reduced the mean error by about a third (Smith, 2019). Method A kept its error when 5% of the values were outliers (Jones, 2020).

### Claims that summarize many sources

Reviews of a literature need broad claims, such as "Most studies find that X". Such a claim can stay broad if the ledger shows what it rests on:

- If a source states the summary itself, for example a published review, record that source as a `reference`.
- If the summary is yours, record what each source found as a narrower claim. Then record the summary as an inference and list those records in `derived_from`. The [inference example](fields.md#inferences-v070) in the field reference has this form.

If the text states only the summary, the narrower claims can have their anchors on that sentence. Each citation in it then still has its own record, as the [coverage check](checking-a-ledger.md#4-coverage-check) requires. The anchor then marks where the source is cited, not the wording of the narrower claim.

Include the sources that disagree, and cite them in the text too, for example in a clause of their own: "Most studies find that X (A; B), but one does not (C)."

## Reviewing claims

The [support check](checking-a-ledger.md#6-support-check) shows the reviewer only the record. This makes the reviewer harder to mislead, but a condition stated elsewhere in the source stays hidden. Two deeper ways of reading can find it:

| Depth | What the reviewer reads |
| --- | --- |
| Passage | The record only, as in the support check. |
| Section | The section around the passage. The reviewer also searches the rest of the source for conditions, exceptions and contradicting passages. |
| Source | The whole source, read once for all its records. |

For an analysis result or source code, the source is the report or the code file. An inference has no source to read; see [checking inferences](checking-a-ledger.md#inferences-v070).

Deeper reading adds to the support check and does not replace it.

### When to use which depth

Each project decides this and writes it down. An example to adapt:

| Occasion | Depth |
| --- | --- |
| First use of a source | Source |
| New record from a source already used, or a claim whose meaning changed | Section |
| Only the wording of a claim changed | Passage |
| The claim says that a source does not contain something | Source |
| Review of a finished part, and before submission | Source; Section for very long sources |

When a claim changes, review every record that shares its `claim_id`, and every inference that lists one of them in `derived_from`. A claim's `importance` can call for deeper reading than the table gives, never for less.

### Reviewing a finished part

1. **Review by source.** One reviewer per source checks all its records. The reviewer did not write them, and judges each record before reading its `justification`.
2. **Review across sources.** Another reviewer looks at the claims with records from several sources and at the inferences. Do the parts together support the whole claim? Several records from one source count as one source, not as independent support.
3. **Report.** Reviewers do not change the ledger. The authors decide on each finding, and changed records are checked again.

A reviewer can be a person or a model. Give a model the ledger and the sources as data, following the [safety rules](checking-a-ledger.md#safety-first), and treat its verdicts as advice. As in the support check, use a different model from the one that wrote the records.
