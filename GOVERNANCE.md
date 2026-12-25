# Governance

This document describes how the LAW MATE project is maintained and how decisions are made.

## Project Model

LAW MATE currently uses a **maintainer-led** governance model.

- The primary maintainer has final decision authority for roadmap, architecture, releases, and merges.
- Contributors are encouraged to propose changes through issues and pull requests.
- Decisions should prioritize safety, correctness, auditability, and maintainability.

## Roles

### Maintainer

Maintainers are responsible for:

- reviewing and merging pull requests
- triaging issues
- managing releases and changelog updates
- enforcing security, privacy, and HITL safety constraints
- defining project direction and standards

Current maintainers are listed in [MAINTAINERS.md](./MAINTAINERS.md).

### Contributors

Contributors may:

- report bugs and propose improvements
- submit documentation and code changes
- review discussions and provide technical feedback

Contributors do not have merge or release authority unless explicitly granted by a maintainer.

## Decision Making

- **Routine changes** (docs, small fixes, refactors): decided by maintainer review.
- **Significant changes** (architecture, schema, security model, HITL behavior, data handling, public APIs): require maintainer approval and should include design context in an issue or PR.
- **Breaking changes**: must be documented clearly, including migration/rollout notes.

When tradeoffs exist, maintainers evaluate:

1. User and legal-workflow safety
2. Data protection and tenant isolation
3. Auditability and human-review controls
4. Correctness and operational reliability
5. Developer maintainability

## Contribution Process

1. Open an issue or pull request.
2. Discuss scope and risks when needed.
3. Submit focused changes with validation evidence.
4. Maintainer reviews for technical, security, and product fit.
5. Maintainer merges, requests changes, or declines.

## Becoming a Maintainer

Maintainer access is granted by existing maintainers based on sustained, trusted contributions, good judgment on security/safety-sensitive changes, and project needs.

## Security and Conduct

- Security reports follow [SECURITY.md](./SECURITY.md).
- Community behavior follows [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md).
- Maintainers may restrict participation for safety or conduct reasons.
