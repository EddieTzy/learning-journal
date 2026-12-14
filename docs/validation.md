# Validation scope

This project contains both agent instructions and deterministic collection code. Their evidence must be reported separately.

## Automated regression tests

Run `python3 -m unittest discover -s tests -v`.

The current 15 tests use temporary synthetic SQLite databases. They cover:

- Exact parent/descendant scope, including nested attached chats.
- Excluded-source content is not copied; unrelated chats remain outside scope.
- New children are discovered before agent classification.
- Repeated collection leaves existing journal snapshots unchanged.
- New messages within an existing turn, and changes to existing message text.
- Only submitted user text and completed final answers are collected.
- Application database bytes remain unchanged in the fixture.
- Shrinking message history preserves the existing archive and reports failure.
- Missing, detached, archived, restored, and renamed sources.
- Main-thread and side-thread increments together.
- An explicit starting-turn checkpoint.
- Optional run receipts contain counts, not conversation text.

These tests do not assess pedagogical quality, model compliance, or every future schema variation.

## Local live observations — 2026-12-14

On one macOS local Codex setup:

1. Parent-linked discovery located three existing learning side chats. Initial collection captured 27 submitted user/final-assistant messages. A repeat added zero.
2. An isolated replay of real submitted messages collected 26, then one late answer within an existing turn, then zero on repeat. The replay did not modify application data.
3. A normal new main learning turn invoked collection without a sync reminder and updated the learner's Q&A status and progress.
4. A user-authorized question was delivered to an existing knowledge side chat without mentioning synchronization. That side chat invoked the collector and wrote a learning increment. The main thread subsequently invoked collection and merged the explanation into the existing topic rather than creating a duplicate concept.
5. Source/message IDs, file changes, and private run receipts were inspected to distinguish actual learning-thread execution from manual checks in the development conversation.

Private transcripts, source IDs, home-directory paths, screenshots, and runtime databases are not included in this public repository. These observations are not a claim that behavior is universal or that learner mastery was demonstrated by the test question.

## Important observed limitation

The question delivered through the conversation messaging tool in the live test did not appear as a persisted `userMessage` in the local history projection. Its final answer did appear. The test question's provenance was retained separately, rather than inventing a user-message ID or treating the question as spontaneous learner evidence.

Normal submitted user messages in the inspected main and historical side chats were present. Hosts that omit a message cannot be reconstructed perfectly from this projection alone. The collector must not claim full conversational fidelity when the underlying source is incomplete.

## Not yet validated live

- Actual deletion/restoration of user chats: only isolated lifecycle tests were performed.
- Other operating systems, Cloud environments, or other agents' local storage formats.
- Unattended background synchronization, scheduling, or host hooks: none are implemented.
- Reliable compliance by all models across arbitrarily long sessions.

When the database schema changes, collection should fail visibly and preserve archived material. An agent must still verify semantic merges, avoid conflating instruction with understanding, and disclose incomplete source coverage.
