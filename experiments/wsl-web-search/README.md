# WSL conversations search adapter projection — issue #7

Deterministic offline projection of the exact webview adapter used by the
/conversations/search UI path. It answers a narrow question: which fields from
that static search-result object are retained by this UI branch.

The experiment reads only the package-owned webview ASAR through the accepted
integrity reader. It does not call the route, open the user's profile/database,
inspect credentials, or infer the complete provider response schema.

## Method

The extractor requires the exact /conversations/search JavaScript string
literal, not a raw substring. It anchors on the surrounding safeGet call,
captures the mapper named by the following items.map call, and resolves the
nearest preceding function definition for that mapper symbol. Nearest-definition
resolution matters because minified webpack chunks reuse short names across
different modules.

Only simple dotted expressions in the mapper return object are accepted.
Ambiguous duplicate search calls fail closed. Three derived DuckDB/Parquet
tables are compared both ways with EXCEPT ALL, reopened read-only, tied to the
extractor/package identity, and completed by manifest.json written last.

## Reproduce

From experiments/wsl-web-search using the accepted hash-pinned DuckDB
environment:

    PYTHONPATH=../wsl-semantic:../wsl-search python -m unittest -v test_web_search_static
    PYTHONPATH=../wsl-semantic:../wsl-search python web_search_static.py web-search-a
    PYTHONPATH=../wsl-semantic:../wsl-search python web_search_static.py web-search-b
    cmp web-search-a/manifest.json web-search-b/manifest.json

Generated DuckDB/Parquet snapshots stay local and are ignored by Git.

## Accepted WSL observation: package 26.1123.92249

Extractor SHA256:
29a6cf470e2f9cc9821e3851ae101708230583065cf972fc4d1e40f1b4309703

Test SHA256:
6eaf491f6295a4f72eba2bebfe763a20581314995f4713e3e44e335e699deb49

Six fixture tests PASS. Two independent real-package runs produced
byte-identical manifests and Parquet parity PASS.

| table | rows | logical SHA256 |
| --- | ---: | --- |
| conversation_search_adapters | 1 | 9d02ae51aae5ae0a4a15e90024abc7add79055d06dd4a224d4179d4463a7f55b |
| conversation_search_fields | 2 | b1ffe5b73dcaccf32829332dd3172d6ecfba9267a61a310220f69cc21f1a1de0 |
| conversation_search_query_fields | 2 | 9ccbcd2d5aa15cf6cc8d03ecd206286196e0a05882655cdf3dbe0d94c2c7959a |

The unique accepted source is:
webview.asar:webview/assets/async/923712.fe1720475a.js

Its static adapter is a safeGet of /conversations/search. The mapper body
SHA256 is:
0f608bca8cd002f689586229bf369218ce9b780d3765e886971aa6b820e7ce24

The mapper retains exactly:

- conversationId from e.conversation_id
- title from e.title

It does not retain a mapping field. The statically observed query object has
cursor and query fields.

## Evidence boundary

This establishes only what this UI adapter keeps after the static safeGet
result is returned. It does not prove that the server response itself contains
only these fields; the server may return additional fields that this mapper
discards. It also does not prove route availability or authorize a live request.

Combined with the accepted metadata catalog projection, this narrows the
current package evidence: the local ChatGPT catalog stores metadata, and this
search UI branch also reduces search results to ID plus title. Neither accepted
surface establishes a local full-message corpus.
