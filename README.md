# WebSec Scanner — Automated VAPT Pipeline

**Author:** Usama Mustafa
**Domain:** Web application security · Vulnerability assessment · Automated pentesting
**Stack:** Bash · Python · Selenium · nmap · OpenSSL · WordPress

A multi-phase automated penetration-testing framework covering DNS enumeration, port and service scanning, SSL/TLS weakness detection, OWASP header analysis, web app fuzzing, WordPress-specific QA scanning, and consolidated HTML / PDF reporting.

---

## Components

- **`universal_pentest.sh`** — orchestrator: DNS enumeration → nmap port scan → service fingerprinting → SSL/TLS audit → HTTP header audit → web app probing → report
- **`webappscanner/`** — generic web application scanner: OWASP Top-10 checks, header analysis, common-misconfiguration probes
- **`website-scanner/`** — DNS, certificate, and TLS-focused scanner (cipher suites, protocol versions, certificate chain integrity)
- **`wp-qa-scanner/`** — WordPress-specific scanner with rule-based checks for common QA / accessibility / security issues (mobile nav rendering, color contrast, unused fonts, horizontal overflow, admin bar exposure, etc.)

## Run

```bash
chmod +x universal_pentest.sh
./universal_pentest.sh <target>
```

Or invoke individual scanners directly — see the README in each subfolder for component-specific usage.

## Reports

Outputs are generated as both HTML (interactive) and PDF (deliverable) — suitable for VAPT engagement reports against ISO 27001 / OWASP rubrics.

## Scope

This toolkit is intended for **authorised** security testing — pentest engagements, internal QA pipelines, CTF prep, security education. Do not run it against systems you do not own or have explicit permission to test.

## License

MIT
