# Local examples (synthetic)

The following commands require your own authorized free-tier key. Described outputs
are expected behavior, not recorded live inference results.

```bash
./scripts/run.sh "۲۵ × ۴" --json
./scripts/run.sh "به انگلیسی ترجمه کن: دمای محیط ثابت بود."
./scripts/run.sh "Summarize: Pump A was inspected. No faults were identified."
./scripts/run.sh "Explain what a PLC is." --router llm
./scripts/run.sh "این متن را خلاصه کن و خلاصه را ترجمه کن به انگلیسی: دما افزایش یافت و دستگاه خاموش شد."
./scripts/run.sh "Translate 'sensor' to Persian, and separately calculate 7*8." --json
./scripts/run.sh "Translate this." --route-only
```

Expected numeric results for the calculator cases: 100 and 56.
The incomplete translation request should clarify, not guess.
