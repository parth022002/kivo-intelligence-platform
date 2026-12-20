# ADR 0003: Provider-Neutral AI Gateway

- Status: Accepted
- Decision: Domain modules call an internal AI gateway rather than vendor SDKs directly.
- Consequences: Define typed interfaces for chat, embeddings, structured output, and evaluation; record provider/model/version metadata and test adapters independently.
