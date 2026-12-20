# ADR 0001: Start with a Modular Monolith

- Status: Accepted
- Decision: Build the backend as a modular FastAPI application with clear domain boundaries.
- Context: Shared foundations and multiple studios are required, but microservices add unnecessary operational complexity before boundaries are proven.
- Consequences: Keep modules isolated and APIs typed; extract a service only when justified by scale or team ownership.
