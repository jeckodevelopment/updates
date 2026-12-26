# Jecko Development — Joomla Update Server

Central public mirror of stable Joomla extension update feeds. The ZIP packages stay in the individual GitHub Releases. No FTP/SFTP or hosting credentials are required.

| Feed | Source | Current stable release at migration |
| --- | --- | --- |
| `jdlearn.xml` | jd_learn GitHub Releases; immutable initial 1.0.0 seed | 1.0.0 |
| `jd-image-optimizer.xml` | jd-image-optimizer main updates.xml | 0.1.1 |
| `operaplus-extensions.xml` | operaplus-extensions stable release updates.xml | 2.5.0 |
| `tpl-operaplus.xml` | tpl_operaplus main updates/stable.xml | 2.4.15 |

A publication validates the latest non-draft, non-prerelease GitHub Release, exact feed identity/version and GitHub ZIP URL, and SHA-256 of the public ZIP. Only after all four feeds pass does the workflow deploy. A failed check leaves the previous Pages deployment intact. The original source XML is preserved byte for byte. The workflow refreshes twice hourly or on manual dispatch; GitHub's scheduled runs may be delayed.

The published 1.0.0 of JD Learn does not include an update XML release asset. Its exact already-verified feed is preserved as the initial seed. Future JD Learn versions must publish `jdlearn.xml` as a stable release asset; no replacement of the 1.0.0 package or tag is required.

## Migration

Existing feed URLs remain active until the central HTTPS endpoints and the native Joomla updater have been verified. GitHub-hosted legacy URLs can remain unchanged; they require no FTP. For the existing JD Learn website URL, configure a permanent, path-specific HTTPS redirect only after the central endpoint is verified. For the future canonical domain, configure and verify a dedicated subdomain in GitHub Pages and DNS; do not change the main website DNS.

Older extensions with no confirmed active public update feed are not automatically enrolled. Add each only after checking its manifest, public stable release, and compatibility.

## Run locally

```sh
python3 tools/build.py
```

This creates the generated static `public/` directory, which the Pages workflow uploads.
