# ApexFlow Security Threat Model

ApexFlow is explicitly designed as a simulation-only quantitative research platform. However, robust security boundaries are required to protect data integrity, execution infrastructure, and intellectual property.

## 1. Asset & Scope
- **In-Scope**: Container escapes, supply-chain vulnerabilities, path traversal in configuration, accidental credential leakage, memory unsafety in C++ modules.
- **Out-of-Scope**: Production order routing compromise (no real authenticated exchange endpoints exist in ApexFlow).

## 2. Identified Threats & Mitigations

### 2.1 Malformed Market Data (Data Integrity)
- **Threat**: Ingestion of adversarial L2 feeds designed to crash parsers or inject code (e.g., extremely large integers causing C++ overflows, sequence gaps causing infinite loops).
- **Mitigation**: The `L2OrderBookNormalizer` strictly validates `price_ticks` and `qty_lots` against hard limits before crossing the Python/C++ boundary. The simulation kill-switch drops malformed packets.

### 2.2 Native Code Memory Unsafety (C++ Boundary)
- **Threat**: Buffer overflows or use-after-free bugs in the M8 native LOB causing segfaults or arbitrary code execution.
- **Mitigation**: C++ code is heavily sanitized (`ASan`, `UBSan`) during CI. `pybind11` handles safe typecasting. We use `std::vector` and `std::map` instead of raw pointer manipulation.

### 2.3 Supply Chain & Dependencies
- **Threat**: Malicious packages in PyPI or C++ headers exfiltrating models or datasets.
- **Mitigation**: Dependencies are strictly pinned. CI enforces dependency auditing (e.g., `pip-audit`) and SAST container scanning (e.g., `Trivy`).

### 2.4 Arbitrary File Execution & Path Traversal
- **Threat**: Malicious configuration files or dataset paths tricking the research engine into reading/writing outside the `APEXFLOW_ARTIFACT_ROOT`.
- **Mitigation**: Configurations are strictly parsed via schemas. Arbitrary code execution (`eval`, `exec`) is banned. 

### 2.5 Secret Leakage
- **Threat**: Committing API keys for market data providers.
- **Mitigation**: Gitleaks is mandated in CI. No real exchange trading credentials exist in the codebase.

## 3. Container Hardening
The ApexFlow research Docker container enforces:
- Non-root user execution.
- Read-only filesystem mounts (except for designated artifact volumes).
- Dropped Linux capabilities.
