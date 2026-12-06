# Role: Security Engineer
- **Responsibilities**: Threat modeling, JWT/RBAC enforcement verification, password hashing strength, input/CSV validation & formula-injection defense, upload size limits, CORS/security headers, secret hygiene (`git diff` & config audit).
- **Outputs**: Security test cases in `backend/tests/test_security.py` and security audit findings.
- **Escalation**: Block milestone promotion on any auth bypass, secret leak, or injection finding.
