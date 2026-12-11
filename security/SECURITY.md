# Security

This repository contains a static portfolio website. It does not intentionally collect, process or store visitor-submitted personal information.

## Security design

- The site uses local HTML, CSS, JavaScript and image assets. It does not require a runtime framework, package manager or third-party JavaScript library.
- The site does not include forms, authentication, payment processing, analytics scripts or embedded third-party widgets.
- JavaScript is limited to the responsive navigation and current-year display. It does not process untrusted HTML or use `eval`, `innerHTML` or dynamic code execution.
- A Content Security Policy is declared in the HTML to restrict scripts, styles, images and other resource types to the site itself, with data URLs permitted for images only.
- External profile links use `rel="noopener noreferrer"` when opened in a new tab.

## Hosting considerations

GitHub Pages controls the HTTP response headers for the hosted site. A meta-delivered Content Security Policy cannot replace response headers such as `Strict-Transport-Security`, `X-Content-Type-Options`, `Referrer-Policy` or `Permissions-Policy`. These should be configured at an appropriate hosting or proxy layer if available. Do not assume that a repository file can configure arbitrary GitHub Pages response headers.

## Maintenance

- Keep the site dependency-light and review any proposed third-party resource before adding it.
- Do not commit passwords, API keys, private keys, personal identity documents or other secrets.
- Review changes before merging them into the deployment branch.
- Re-test navigation, links, responsive layouts and browser console output after changes.

## Reporting

For a security concern about this portfolio repository, contact the repository owner through the public contact details on the website. Please do not include sensitive personal information in a public issue.
