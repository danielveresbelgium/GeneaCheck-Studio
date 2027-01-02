# 1.0.8 source review

Full GEDCOM export retains all personal details. Research filters do not apply. Studio asks for consent on each export. A local temporary file contains the full data during verification. Use a private destination directory. Cancellation is cooperative. A system crash may leave temporary data. No linked media is retrieved by the export. Access controls for CLI and MCP are unchanged. Only import files whose origin you trust.

# 1.0.7 source review

The duplicate scan uses visible individuals and eligible families. Restricted projections omit occupation scoring and use visible source evidence. GUI workers return results to the owner thread for project and database checks. Existing MCP permissions and approval checks remain in force. No dependencies were added. Distribution checks remain pending.

# 1.0.6 source review

Studio checks the current project permissions again after the final branch computation. A received cancellation invalidates the pending request. A committed operation still requires Undo. Markdown tables escape embedded image syntax. Review free text and ambiguous contact details before sharing. Distribution checks are pending.

# 1.0.5 changes

No new third-party dependencies. Branch requests use the local Studio confirmation and revision checks in [MCP security](docs/mcp/security.md). Retain the prior release’s privacy and file handling precautions. The following assessment is historical.

# 1.0.4 local validation

The diagnostic viewer does not request network access. Local JSON contains references. Choose a private, unsynced location. PyPI release advisory check on 2026-12-29 found the Pillow advisory below. Native risk decisions below are inherited from the earlier assessment and require review for public distribution.

# RC3 security decisions • 2026-12-23

Assessment applies to the Windows ZIP and current workflows. Local files, media and remote providers remain trust boundaries. Use controlled projects and consented data. Untrusted files are not sandboxed. MCP is local stdio. The GUI also makes HTTPS requests via QNetworkAccessManager. See the release evidence for the packaged TLS probe, native hashes and tests.

## Optional update checks

Public /releases/latest with fixed repository, HTTPS and restricted redirect hosts. No automatic download, extraction or execution. Only numeric stable tags greater than the current version qualify. Download requires one expected asset with matching HTTPS URL, size and SHA-256. Internet zone marking is retained on Windows. Use NTFS. A compromised GitHub account or endpoint is outside this check. Local binaries and installer have no publisher signature. Stop on SmartScreen or publisher doubts.

## Fixes and applicability

* [OpenSSL 3.5 advisories](https://openssl-library.org/news/vulnerabilities-3.5/) list 3.5.0 through 3.5.10 for CVE-2026-120664 and CVE-2026-95690. RC3 uses 3.5.10 plus the two upstream 3.5.11 code fixes [7b8b769](https://github.com/openssl/openssl/commit/7b8b76968ed09e0d9b9e4a920f269c4b639953f9) and [efa1372](https://github.com/openssl/openssl/commit/efa1372d949a1ceb61063aa4cd9fb89caeca1257). The runtime version string remains 3.5.10. Verify the DLL hashes in Native-files.csv. Both patches reverse-check against the build tree. Upstream v3ext and dtlstest passed. Qt's OpenSSL q_X509Callback collects errors and normally continues verification. This makes the certificate CPU issue relevant if that backend is selected. Schannel was the Qt default on the build host. Python ssl uses the patched libraries independently. Studio uses neither DTLS nor UDP handshakes. The DTLS memory issue is fixed even though no trigger was identified.
* [Qt CVE-2026-124650](https://www.qt.io/blog/security-advisory-cve-2026-124650-qt) affects QtGui 6.12.1. Accepted low exposure for this release. Studio does not register untrusted fonts via QFontDatabase, ship QML FontLoader or import font files. PDFium handles PDF glyphs separately. Installed fonts remain a local dependency. A malicious color font can crash an affected loader. Revisit before enabling font imports and adopt the vendor fix in 6.12.2 or equivalent maintenance build. No claim that Qt itself is patched.
* [Pillow CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) affects versions through 13.0.0. No ImageMath operations in the application and no _imagingmath extension in the frozen payload. Reading a TIFF alone does not trigger the affected arithmetic. Recheck if image transformations change.

## Targeted parser review

* PDFium 161.0.8216.0 is used for preview. The [December release](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_01009249016.html) and [December 15 update](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_0515809033.html) were checked by Chromium bug number against [revision ancestry](https://pdfium.googlesource.com/pdfium/+log/5f9b5daac01fad24c0d6604d120922ce10a7b910). CVE-2026-147868, 147964, 148027, 147995 and 153142 map to changes ba50ddfb/f4759310, 02829e81, 4f93283f, 1799c8d5 and 2a42d28d respectively. See evidence/pdf.log. This is source ancestry evidence, not an independent binary reproducibility claim.
* [lxml 6.2.1](https://github.com/lxml/lxml/releases) addresses parser edge cases left by 6.2.0 including GHSA-59qx-3jjv-x996. The [Windows dependency set](https://github.com/lxml/libxml2-win-binaries/tree/2026.11.23) matches libxml2 2.11.9 and libxslt 1.1.45. [Windows backports](https://github.com/winlibs/libxml2/commits/c8797dc3b7964fabdb94d0b3176afb461afbd40b) include CVE-2026-86137, 86138 and 86140 through 86144. No custom untrusted XSLT execution found. CPython uses [Expat 2.11.0](https://github.com/libexpat/libexpat/releases/tag/R_2_11_0). The exact static Windows build association remains inferred from release dates and reported versions.
* Qt source attribution identifies libpng 1.6.59, libjpeg-turbo 3.2.1, TIFF 4.7.2 and WebP 1.6.0. [libpng advisories](https://github.com/pnggroup/libpng/security/advisories) list CVE-2026-46675 fixed in 1.6.59. [WebP history](https://github.com/webmproject/libwebp/blob/main/NEWS) places CVE-2023-4863 before 1.6.0. Pillow reports libjpeg-turbo 3.2.0. [CVE-2026-75466](https://github.com/advisories/GHSA-8cx9-6hv6-67qj) requires the TurboJPEG 12/16-bit PNG loading API. Studio uses ordinary Pillow/Qt readers, with no identified call to that API. No automatic exclusion of malicious JPEG, TIFF, AVIF or JPEG2000 files. The [TIFF](https://libtiff.gitlab.io/libtiff/), [AVIF](https://github.com/AOMediaCodec/libavif/releases) and [OpenJPEG](https://github.com/uclouvain/openjpeg/blob/master/CHANGELOG.md) checks do not establish complete static patch coverage, particularly for transitive AV1 decoders.
* SQLite remains 3.55.0, beyond the [3.54.0 fix](https://sqlite.org/cves.html) for CVE-2026-119371. No new security claim is made for independent system libraries, arbitrary future plugins or the entire development environment.
