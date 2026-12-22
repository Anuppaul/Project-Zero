# Security

Treat every generated executable as untrusted. Use a disposable offline VM without credentials, shared host folders or elevated privileges. Review byte changes before execution. A matching digest establishes byte identity against a trusted revision. It cannot establish safe behavior.

For a suspected security problem, use the repository Security tab to report privately if available. Otherwise request a private contact in an issue without including exploit details or sensitive files. Include the affected commit, environment, observed impact and a minimal benign reproduction privately.

Only the current research prototype is maintained. There is no production support or security certification.
