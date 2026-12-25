# Security Policy

## Supported Versions

LAW MATE is under active development. Security fixes are applied to the current maintained branch.

| Version | Supported |
|---|---|
| `main` | Yes |
| `1.2.x` | Best effort (current package line) |
| Older releases | No |

## Reporting a Vulnerability

Do not report security vulnerabilities in a public GitHub issue, pull request, discussion, or chat log.

Use one of these private channels:

1. **GitHub Private Vulnerability Reporting** (preferred): open a private report from the repository Security tab if it is enabled.
2. **Private maintainer contact**: if private reporting is unavailable, contact the maintainer listed in [MAINTAINERS.md](./MAINTAINERS.md) through a private GitHub channel and include only the minimum details needed to start triage.

When reporting, include:

- A clear description of the issue and affected component.
- Reproduction steps or a proof of concept.
- Impact assessment (data exposure, auth bypass, RCE, prompt injection, tenant isolation, etc.).
- Affected version/commit, configuration, and environment.
- Any suggested mitigation.

Please do not include real secrets, production credentials, personal data, privileged legal documents, or client matter data in reports.

## Response Expectations

- **Acknowledgement target:** within 3 business days.
- **Initial triage target:** within 7 business days.
- **Fix timeline:** depends on severity and complexity; critical issues are prioritized.

Maintainers may request additional details and will coordinate disclosure timing after a fix or mitigation is available.

## Security Scope

Reports are especially relevant for:

- Authentication, session handling, RBAC, or tenant-isolation bypasses.
- Exposure of secrets, API keys, audit logs, or personal/confidential/privileged data.
- Prompt injection, data exfiltration, unsafe tool execution, or sandbox escape paths.
- Unsafe document ingestion/parsing behavior.
- SQL injection, SSRF, XSS, CSRF, command injection, or dependency vulnerabilities with exploitable impact.
- Queue/worker abuse that can bypass HITL, audit, or authorization controls.

## Secure Development Notes

- Never commit `.env` files, API keys, session secrets, encryption keys, or provider credentials.
- Use strong random values for `SESSION_SECRET`, `HMAC_SECRET`, and `ENCRYPTION_KEY` (minimum 32 characters).
- Keep confidential and privileged data local when required by policy/configuration.
- Treat uploaded documents and external content as untrusted input.
- Preserve auditability: agent actions, approvals, and sensitive operations must remain traceable.

## Disclosure Policy

Please allow maintainers reasonable time to investigate and remediate before public disclosure. Once resolved, maintainers may publish an advisory describing impact, affected versions, and mitigation.
