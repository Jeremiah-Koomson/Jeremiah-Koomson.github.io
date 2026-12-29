# Jeremiah Koomson | Cybersecurity Portfolio

A responsive, editorial-style static portfolio for presenting cybersecurity interests, professional experience, education and personal technical projects.

**Live site:** https://jeremiah-koomson-portfolio.pages.dev

## Technology

- Semantic HTML
- Custom CSS
- Small vanilla JavaScript file
- No framework, package manager, external font, analytics script or third-party runtime dependency

## Structure

```text
.
├── index.html
├── profile-photo.jpg
├── assets/
│   ├── css/style.css
│   └── js/main.js
├── projects/
│   └── jehsl.html
└── security/
    └── SECURITY.md
```

## Development and publishing

The `main` branch contains the approved portfolio currently published at the live site. Further changes are developed on a separate branch, reviewed, and merged only after approval.

GitHub Pages is not the live hosting destination for the current portfolio deployment.

## Content accuracy

The site distinguishes implemented lab components from planned work. JEHSL currently includes a Proxmox host, a Windows Server 2022 domain controller with Active Directory and DNS, a Windows 11 domain-joined client, and separate Kali Linux learning environments. Architecture documentation and infrastructure assessment are complete at the phase level; network implementation is on hold and has not started. Wazuh/SOC capabilities, security-assessment exercises, digital-forensics workflows and Azure/Entra ID integration are planned additions, not claims of completed implementation.

The MSc entry reflects that final-semester examinations were completed in November 2026 while formal completion confirmation remains pending. Update this wording only when the status is formally confirmed.

## Security

See [Security](security/SECURITY.md) for the site's security design and maintenance notes. This is a static portfolio, not a security product. No website can be guaranteed completely secure.
