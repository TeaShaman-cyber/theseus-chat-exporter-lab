# Design: web-search-adapter

## Non-goals

No live provider request, no inference that the server response lacks fields the UI discards, no user profile/database inspection, and no claim that static code necessarily executes.

## Affected areas

- experiments/wsl-web-search/web_search_static.py — deterministic endpoint-adapter extractor.
- experiments/wsl-web-search/test_web_search_static.py — synthetic controls.
- experiments/wsl-web-search/README.md — real WSL acceptance and evidence boundary.
- .github/workflows/qa.yml — clean fixture QA.

## Approach

Read only package-owned webview ASAR JavaScript through the accepted integrity reader. Identify the exact /conversations/search JavaScript literal, require exactly one containing source file, anchor on its safeGet call, capture the mapper used by the following items.map call, and resolve the nearest preceding function definition for that minified symbol. Parse only simple dotted field expressions from its single return object. Record whether mapping is retained and the static query parameter names.

Generated data consists of three derived DuckDB/Parquet tables. Verify each table bidirectionally with EXCEPT ALL, reopen read-only, bind extractor/package identity and write manifest last.

## Evidence and testing

Synthetic tests cover nearest-definition selection, mapping retention, exact-route literal vs substring, ambiguous duplicate search calls, DuckDB/Parquet parity, no-overwrite and source-change rejection. Real WSL acceptance requires two byte-identical manifests for the same package identity.

## Spec impact

No-op delta: core semantics unchanged.
