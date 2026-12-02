# Proposal: web-search-adapter

## Motivation

Issue #7 now deterministically maps the ChatGPT metadata catalog and search namespaces, but the exact response adapter used by the webview /conversations/search path remained a manually inspected finding.

## Current behaviour

The accepted static-search projection proves that the UI route literal exists, but it does not record which fields from a search result survive into the local UI result object.

## Proposed solution

Add a fail-closed static projection that binds the unique /conversations/search safeGet call to its nearest preceding mapper in the same bundle segment and records the mapped output fields plus query-field names.

## Specs affected

### New specs

None.

### Modified specs

- default:export/core: existing offline/provenance requirements preserved.
  - Depends on (added): none

## Impact

Experimental package-static research only. No live endpoint call, user database/profile/history read, credentials, runtime interception or production corpus write.

## Technical context

Minified webpack bundles reuse short function names across modules, so global function-name lookup is unsound. The parser must anchor on the exact search route and choose the nearest preceding definition of the mapper named by the result .items.map call. It must also distinguish a standalone JS route literal from a substring occurrence inside another string.

## Open questions

The static adapter can establish which fields this UI branch retains, but not the complete server response schema or whether a provider endpoint is available to an external acquisition workflow.
