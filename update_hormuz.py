#!/usr/bin/env python3
"""Research and write the daily Hormuz brief using OpenAI Responses web search."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "site-data.json"
TZ = ZoneInfo("America/Detroit")

SOURCE = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "label": {"type": "string"},
        "url": {"type": "string"}
    },
    "required": ["label", "url"]
}

def source_list():
    return {"type": "array", "items": SOURCE}

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "edition_date": {"type": "string"},
        "passage": {"type":"object", "additionalProperties":False, "properties":{
            "headline":{"type":"string"},"summary":{"type":"string"},"sources":source_list()
        }, "required":["headline","summary","sources"]},
        "president": {"type":"object", "additionalProperties":False, "properties":{
            "name":{"type":"string"},"detail":{"type":"string"},"sources":source_list()
        }, "required":["name","detail","sources"]},
        "defcon": {"type":"object", "additionalProperties":False, "properties":{
            "status":{"type":"string"},"detail":{"type":"string"},"sources":source_list()
        }, "required":["status","detail","sources"]},
        "breaking_news": {"type":"object", "additionalProperties":False, "properties":{
            "headline":{"type":"string"},"detail":{"type":"string"},"is_breaking":{"type":"boolean"},"sources":source_list()
        }, "required":["headline","detail","is_breaking","sources"]},
        "threat": {"type":"object", "additionalProperties":False, "properties":{
            "level":{"type":"string"},"detail":{"type":"string"},"sources":source_list()
        }, "required":["level","detail","sources"]},
        "diplomacy": {"type":"object", "additionalProperties":False, "properties":{
            "intro":{"type":"string"},"positions":{"type":"array","items":{
                "type":"object","additionalProperties":False,"properties":{
                    "party":{"type":"string"},"update":{"type":"string"}
                },"required":["party","update"]
            }},"sources":source_list()
        }, "required":["intro","positions","sources"]},
        "trade": {"type":"object", "additionalProperties":False, "properties":{
            "intro":{"type":"string"},"measures":{"type":"array","items":{
                "type":"object","additionalProperties":False,"properties":{
                    "label":{"type":"string"},"rate":{"type":"string"},"detail":{"type":"string"},"sources":source_list()
                },"required":["label","rate","detail","sources"]
            }}
        }, "required":["intro","measures"]}
    },
    "required":["edition_date","passage","president","defcon","breaking_news","threat","diplomacy","trade"]
}


def response_text(payload: dict) -> str:
    for item in payload.get("output", []):
        if item.get("type") == "message":
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    return content.get("text", "")
    raise RuntimeError("The API response did not contain structured output text.")


def main() -> None:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Set the OPENAI_API_KEY repository secret before running this workflow.")
    today = datetime.now(TZ).date().isoformat()
    model = os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")
    request_body = {
        "model": model,
        "tools": [{"type":"web_search"}],
        "tool_choice":"required",
        "max_output_tokens": 7000,
        "instructions": (
            "You are the research editor for a concise public daily briefing on the Strait of Hormuz. "
            "Use web search for every update. Prefer primary sources: UKMTO/JMIC, official government and military "
            "releases, USITC/CBP/USTR, and reputable wire services. Use the newest verifiable information available "
            "as of the stated edition date. Put an ISO date in edition_date exactly as supplied. "
            "Never invent events, dates, quotes, traffic counts, negotiations, tariffs, or citations. "
            "For each important claim, include direct HTTPS URLs and short publisher/date labels in sources. "
            "If a fact cannot be verified, say so plainly. Do not infer a DEFCON level; use Undisclosed unless "
            "an authoritative public source explicitly confirms it; if verified, return the numerical level as a single digit. "
            "For breaking_news, independently find the latest significant verified development in the ongoing Iran-related conflict, "
            "including directly related military, maritime, or diplomatic news. Provide a short headline, a concise factual detail "
            "with an explicit event or publication date, and direct HTTPS source links. Mark is_breaking true only for a material "
            "development reported in the preceding 24 hours; otherwise use false and the most recent verified update. "
            "If none can be verified, use an empty sources list and is_breaking false. Do not recycle old news as breaking. "
            "The president field is independent of DEFCON: verify the current U.S. president against an official source. "
            "Separate reported facts from analysis. "
            "Keep each section concise and neutral. For passage, summarize whether transit is open, restricted, "
            "or unknown and distinguish official policy from observed ship movements. For diplomacy, summarize "
            "positions and whether an agreement is confirmed. For trade, list only current selected U.S. measures, "
            "clearly label proposals versus measures in force, and include effective dates/status. Do not imply all "
            "goods share a single tariff. Return data matching the JSON schema only."
        ),
        "input": f"Research and update the Hormuz Daily Brief for {today} (America/Detroit).",
        "text": {"format": {"type":"json_schema", "name":"hormuz_daily_brief", "strict":True, "schema":SCHEMA}}
    }
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(request_body).encode("utf-8"),
        headers={"Authorization":f"Bearer {api_key}", "Content-Type":"application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            payload = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAI API returned HTTP {exc.code}: {body[:1200]}") from exc
    data = json.loads(response_text(payload))
    if data.get("edition_date") != today:
        raise RuntimeError(f"Refusing to publish unexpected edition date: {data.get('edition_date')!r}")
    for field in ("passage", "president", "defcon", "breaking_news", "threat", "diplomacy", "trade"):
        if not isinstance(data.get(field), dict):
            raise RuntimeError(f"Missing or invalid section: {field}")
    for section in (data["passage"], data["president"], data["defcon"], data["breaking_news"], data["threat"], data["diplomacy"]):
        for source in section.get("sources", []):
            if not source.get("url", "").startswith("https://"):
                raise RuntimeError("Refusing to publish a source URL that is not HTTPS.")
    for measure in data["trade"].get("measures", []):
        for source in measure.get("sources", []):
            if not source.get("url", "").startswith("https://"):
                raise RuntimeError("Refusing to publish a source URL that is not HTTPS.")
    # Preserve the last verified president if the research output confuses this field with DEFCON.
    president = data["president"]
    name = str(president.get("name", "")).strip()
    detail = str(president.get("detail", ""))
    official = any(
        str(s.get("url", "")).startswith(("https://www.whitehouse.gov/", "https://www.usa.gov/"))
        for s in president.get("sources", [])
    )
    if not name or name.lower() in {"undisclosed", "unknown", "not verified", "unverified", "n/a", "not disclosed", "not available"} or "defcon" in (name + " " + detail).lower() or not official:
        previous = json.loads(OUTPUT.read_text(encoding="utf-8"))["president"]
        data["president"] = previous
        print("President research was invalid; retained the last verified record.")
    temporary = OUTPUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    print(f"Updated {OUTPUT.name} for {today} using {model}.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Update failed: {exc}", file=sys.stderr)
        sys.exit(1)
