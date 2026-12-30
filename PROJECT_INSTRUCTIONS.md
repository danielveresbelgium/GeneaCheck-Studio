# Release checks

Use synthetic projects only. Run validate_translations.py, unittest discovery and Build.bat, then repeat with FROZEN_CLI and FROZEN_MCP set to 1. Check all three GUI self-tests and verify package manifests.

Run the [mandatory documentation checks](CONTRIBUTING.md#required-documentation-checks-for-releases) before packaging, against the staged files and draft, and after publishing. Stop on failure. Keep the tag and checksums of previous releases intact.
