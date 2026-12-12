# Security

This repository contains a static portfolio website. It does not intentionally collect, process or store visitor-submitted personal information.

## Security design

- The site uses local HTML, CSS, JavaScript, image and PDF assets. It has no server-side application, database, login, payment flow, visitor form or third-party runtime library.
- JavaScript is limited to responsive navigation and the current-year display. It does not process untrusted HTML or use `eval`, `innerHTML` or dynamic code execution.
- The homepage and JEHSL case study use a restrictive meta-delivered Content Security Policy (CSP): same-origin scripts, styles, images and fonts; no connections, frames, media, objects or workers; no forms; no base URL override; and HTTPS upgrade for insecure resource requests.
- Both pages set a restrictive referrer policy.
- External profile links opened in a new tab use `rel="noopener noreferrer"`.
- A GitHub Actions workflow runs repository-level checks for CSP and referrer policy, inline script/style/event-handler regressions, unsafe JavaScript DOM/code-execution patterns, broken local links, remote CSS resources, common high-confidence secret formats and missing local assets. The secret-pattern scan is intentionally lightweight and does not replace GitHub secret scanning or a dedicated scanner.
- Dependabot checks GitHub Actions workflow dependencies for updates.

## Hosting limitations

GitHub Pages controls the HTTP response headers for the hosted site. A meta-delivered CSP is useful but is not equivalent to an HTTP response header. In particular, directives such as `frame-ancestors` cannot be enforced through a CSP meta element. The repository cannot set arbitrary response headers for GitHub Pages.

Where a supported hosting layer or reverse proxy is introduced, configure and verify response headers there, including:
- `Strict-Transport-Security` (only when the whole site is HTTPS-ready and the host supports it)
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy` with only required browser features enabled
- `Content-Security-Policy` as an HTTP response header, including `frame-ancestors 'none'`

Do not add a second, conflicting CSP at a proxy without testing it. Multiple CSP policies are enforced together and can unintentionally break the site.

## Repository and account security

- Keep the `main` deployment branch protected from direct pushes, force pushes and deletion where GitHub plan and repository settings permit.
- Prefer pull requests from `portfolio-upgrade` into `main`; review the diff and automated checks before merging.
- Enable two-factor authentication or a passkey on the GitHub account and keep recovery methods secure.
- Enable GitHub secret scanning and push protection if available for the repository/account.
- Keep GitHub Actions permissions read-only unless a workflow genuinely needs more.
- Never commit passwords, API keys, private keys, access tokens, identity documents or other secrets.

## Testing status and limitations

The repository workflow performs source-level checks. A passing workflow is not a penetration test and does not prove the deployed site is free of vulnerabilities.

Before describing the live site as security-reviewed:
1. Run the workflow and resolve any failures, including the expanded source and secret-pattern checks.
2. Review the deployed site's HTTP response headers and TLS configuration.
3. Check the deployed pages and downloadable CV in a browser.
4. Reassess after adding forms, analytics, third-party scripts, embedded content, authentication or any backend service.

The CV is intentionally public. Visitors can download and retain copies, so only information intended for public distribution should be included.

## Reporting

For a security concern about this portfolio repository, contact the repository owner through the public contact details on the website. Do not include sensitive personal information in a public issue.
