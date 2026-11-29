# ai-service (`prepforge_ai`)

PrepForge's AI/ML code as its own Python package. The backend installs it in editable mode
(`-e ../ai-service` in `backend/requirements.txt`), so edits here take effect immediately.

```
prepforge_ai/
  config.py        AISettings: LLM / embedding / rerank / STT / answer-search settings
  errors.py        ServiceError (rendered by the backend as a JSON error)
  originality.py   copy detection for generated questions
  providers/       nvidia, embeddings, rerank, stt, answer_search, text helpers
  interview/       AI interviewer and speech metrics
```

This package never imports the backend or its database models. Settings come from environment
variables; inside the backend they are shared with the backend's own settings (see `config.py`).
