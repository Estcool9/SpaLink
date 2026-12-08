# Security and privacy

SpaLink is an independent Home Assistant integration that can control physical spa equipment. It does not replace the manufacturer's safety systems or operating instructions.

- Keep spa network ports on a trusted local/IoT network; do not expose them to the Internet. Device discovery checks model and identity but is not cryptographic authentication.
- Never share account credentials, tokens, LAN passcodes, device MACs, private IPs or URLs, HA backup/config files, or unredacted packet captures.
- Review diagnostic exports and logs before attaching them to a public issue. Use synthetic placeholders for any secrets.
- Do not use the integration to bypass safety interlocks, reset faults, flash firmware or run unauthorized physical tests.

Report ordinary bugs through GitHub Issues with sanitized reproduction steps. For a suspected security vulnerability, use the repository's private vulnerability reporting feature if available, or contact the maintainer through a private channel; do not publish secrets or exploitable details in an issue. Do not assume a particular response SLA or official certification.
