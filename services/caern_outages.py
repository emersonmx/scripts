#!/usr/bin/env -S uv --quiet run --script
# /// script
# requires-python = ">=3.15"
# dependencies = [
#     "httpx2>=2.18.3",
# ]
# ///
import os
import sys
from html import escape
from typing import Any

import httpx2

URL = "https://agencia.caern.com.br/rest/ocorrenciaoperacional"
ID_FIELDS = {"id", "idMunicipio", "idBairro"}
LABELS = {
    "motivo": "Motivo",
    "descricao": "Descrição",
    "areasAfetadas": "Áreas afetadas",
    "dataPrevisao": "Previsão",
    "dataAbertura": "Abertura",
    "dataPrevisaoNormalizacao": "Previsão de normalização",
}
PAGE = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} - Ocorrências CAERN</title>
<style>
:root {{
  color-scheme: light dark;
  --bg: light-dark(#eef4f8, #0e171e);
  --card: light-dark(#ffffff, #17232d);
  --text: light-dark(#1b2a35, #e3ecf2);
  --muted: light-dark(#51636f, #9db0bd);
  --line: light-dark(#d8e3ea, #2a3a46);
  --accent: light-dark(#0369a1, #5cc0f5);
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  padding: 2.5rem 1rem;
  background: var(--bg);
  color: var(--text);
  font: 1rem/1.6 system-ui, sans-serif;
}}
main {{ max-width: 52rem; margin: 0 auto; }}
h1 {{ margin: 0; color: var(--accent); line-height: 1.2; }}
.subtitle {{ margin: .25rem 0 2rem; color: var(--muted); }}
article {{
  margin-bottom: 1.5rem;
  padding: 1.5rem;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: .75rem;
}}
.neighborhoods {{ margin: 0 0 1rem; color: var(--muted); font-size: .9rem; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{
  padding: .6rem 0;
  border-top: 1px solid var(--line);
  text-align: left;
  vertical-align: top;
  overflow-wrap: anywhere;
}}
th {{ width: 11rem; padding-right: 1rem; color: var(--accent); text-align: right; }}
@media (max-width: 36rem) {{
  article {{ padding: 1rem; }}
  th {{ width: 7.5rem; padding-right: .75rem; }}
}}
</style>
</head>
<body>
<main>
<h1>{title}</h1>
<p class="subtitle">Ocorrências operacionais da CAERN</p>
{body}
</main>
</body>
</html>"""


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing environment variable: {name}")
    return value


def load_settings() -> tuple[str, int]:
    apikey = require_env("APIKEY")
    try:
        return apikey, int(require_env("MUNICIPALITY_ID"))
    except ValueError:
        raise RuntimeError("MUNICIPALITY_ID must be an integer") from None


def fetch_content(apikey: str, municipality_id: int) -> Any:
    response = httpx2.get(
        f"{URL}/{municipality_id}",
        headers={
            "Accept": "application/json, text/plain, */*",
            "Authorization": apikey,
            "Content-Type": "application/json",
        },
        timeout=30,
    )
    response.raise_for_status()
    body = response.json()
    # The API reports its real status in the body, even when HTTP says 200.
    if body.get("status") != 200:
        raise RuntimeError(
            f"API error {body.get('status')}: {body.get('message') or 'no message'}"
        )
    return body.get("content")


def find_location(occurrence: dict[str, Any], municipality_id: int) -> dict[str, Any]:
    # An occurrence may also list other municipalities it affects.
    for location in occurrence.get("localizacao") or []:
        if (location.get("municipio") or {}).get("id") == municipality_id:
            return location
    return {}


def affects_others(occurrence: dict[str, Any], municipality_id: int) -> bool:
    return any(
        (location.get("municipio") or {}).get("id") != municipality_id
        for location in occurrence.get("localizacao") or []
    )


def format_occurrence(occurrence: dict[str, Any], municipality_id: int) -> str:
    neighborhoods = find_location(occurrence, municipality_id).get("bairros") or []
    names = ", ".join(item["nome"] for item in neighborhoods) or "-"
    rows = "\n".join(
        f'<tr><th scope="row">{escape(LABELS.get(key, key))}</th>'
        f"<td>{escape('-' if value in (None, '') else str(value))}</td></tr>"
        for key, value in occurrence.items()
        if key != "localizacao" and key not in ID_FIELDS
    )
    return (
        f'<article>\n<p class="neighborhoods">{escape(names)}</p>\n'
        f"<table>\n{rows}\n</table>\n</article>"
    )


def format_page(occurrences: list[dict[str, Any]], municipality_id: int) -> str:
    names = (
        (find_location(item, municipality_id).get("municipio") or {}).get("nome")
        for item in occurrences
    )
    title = next(filter(None, names), f"Município {municipality_id}")
    body = "\n".join(format_occurrence(item, municipality_id) for item in occurrences)
    return PAGE.format(title=escape(title), body=body)


def main() -> int:
    try:
        apikey, municipality_id = load_settings()
        content = fetch_content(apikey, municipality_id)
    except (httpx2.HTTPError, RuntimeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    if not content:
        print("No occurrences found", file=sys.stderr)
        return 1

    # Occurrences shared with other municipalities go last, each group by id.
    content.sort(key=lambda item: (affects_others(item, municipality_id), item["id"]))
    print(format_page(content, municipality_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
