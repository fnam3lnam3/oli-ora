# Domain portfolio and redirects

Registrar: Namecheap Inc. Nameservers for every domain: `dns1.registrar-servers.com`, `dns2.registrar-servers.com` (Namecheap BasicDNS).

Registrant, administrative, and technical contact details are deliberately **not** recorded here. They are on file in the Namecheap account. Keeping them out of the repository means it can safely be made public (for example, to host on free GitHub Pages).

## Portfolio

| Domain | Created | Expires | Role |
|---|---|---|---|
| juliananeelbauer.com | 2025-12-15 | 2035-12-15 | **Canonical site** |
| juliananeelbauer.net | 2025-12-15 | 2030-12-15 | 301 redirect to .com |
| juliananeelbauer.org | 2025-12-15 | 2030-12-15 | 301 redirect to .com |
| neelbauer.net | 2025-12-15 | 2030-12-15 | Held; not configured |
| neelbauer.org | 2025-12-15 | 2035-12-15 | Held; not configured |
| gavinneelbauer.com | 2025-12-15 | 2035-12-15 | Held; not configured |
| gavinneelbauer.net | 2025-12-15 | 2035-12-15 | Held; not configured |
| gavinneelbauer.org | 2025-12-15 | 2035-12-15 | Held; not configured |
| alexandraneelbauer.com | 2025-12-15 | 2035-12-15 | Held; not configured |
| alexandraneelbauer.net | 2025-12-15 | 2035-12-15 | Held; not configured |
| alexandraneelbauer.org | 2025-12-15 | 2035-12-15 | Held; not configured |

Calendar note: juliananeelbauer.net, juliananeelbauer.org, and neelbauer.net expire in **December 2030**, five years before the rest. Enable auto-renew on all eleven, or extend those three to 2035 to align renewals.

## Redirect every juliananeelbauer.* domain to juliananeelbauer.com

### 1. juliananeelbauer.net and juliananeelbauer.org (repeat for each)

Namecheap > Domain List > *domain* > **Manage** > **Advanced DNS**.

1. Under Host Records, delete the default parking entries (typically a `CNAME www` pointing to `parkingpage.namecheap.com` and a URL Redirect for `@`).
2. Add two records:

   | Type | Host | Value | Redirect type |
   |---|---|---|---|
   | URL Redirect Record | `@` | `https://juliananeelbauer.com` | Permanent (301) |
   | URL Redirect Record | `www` | `https://juliananeelbauer.com` | Permanent (301) |

3. Save. Propagation usually takes under 30 minutes.

Test: `http://juliananeelbauer.net`, `http://www.juliananeelbauer.org`, and the `https://` forms of each. If a browser shows a certificate warning on the `https://` forms, Namecheap's redirect service is not presenting a certificate for that host. The robust fix is free: move those two domains' DNS to Cloudflare and add a Redirect Rule (301, preserve path) to `https://juliananeelbauer.com`.

### 2. www.juliananeelbauer.com

Handled by the host. With the `CNAME www` record from README.md, GitHub Pages (or Cloudflare Pages, Netlify, Vercel) redirects `www` to the apex automatically.

### 3. Safety net in code

`js/base.js` sends any visitor arriving on `www.juliananeelbauer.com`, `juliananeelbauer.net`, or `juliananeelbauer.org` to the same path on `https://juliananeelbauer.com`, should any of those hosts ever serve the site directly. Every page also declares its canonical URL, so search engines index only the `.com`.

## Recommended account hygiene

- **Registrar lock**: on for every domain (prevents unauthorized transfers).
- **WHOIS privacy**: Namecheap includes free "Withheld for Privacy." Confirm it is enabled for all eleven, so the registrant phone number and address are not published in public WHOIS.
- **Two-factor authentication** on the Namecheap account. A domain is only as secure as the registrar login.
