# Defaults

Global settings. Override per premise in the `PREMISE.md` front matter (same key). Original preservation, isolation, and hard limits are not settings.

| Key | Default | Options | Effect |
|---|---|---|---|
| output-language | id | code | Language of human-facing artifacts (ISO 639-1); instructions stay English |
| mode | checkpoint | checkpoint, auto | checkpoint: operator decides K1-K3. auto: agent decides K1-K2 (tagged auto); K3 and dropped points stay operator-only |
| depth | standard | standard, deep | deep: 8 stress-test questions instead of 5 |
| branches | 4 | int 3-8 | Number of exploration branches (P4) |
| modul | none | none, misteri | misteri: require `MISTERI.md` and follow `docs/genres/misteri.md` |
| research | off | off, sourced | sourced: factual claims may be researched; cite URL and access date in `Terbuka` |
