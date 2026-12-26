import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.getenv("GITHUB_REPOSITORY_OWNER", "Abdul-Insighht")
README_PATH = Path(__file__).resolve().parent.parent / "README.md"
START_MARKER = "<!-- REPOS:START -->"
END_MARKER = "<!-- REPOS:END -->"

CATEGORIES = [
    ("🔬 Research & Remote Sensing Segmentation", [
        "rrsis", "soct", "uot", "sam", "survey", "dinov3", "depth_anything"
    ]),
    ("🤖 Autonomous Agents & Voice AI", [
        "automobius", "clinic-calling", "voxdesk", "ebay", "salon", "travel-assistant", "virtual-controller", "virtual-mouse", "snakegame"
    ]),
    ("🏥 Medical AI & Healthcare", [
        "rcm", "brain-tumour", "kidney", "xray", "covid", "tda", "calories"
    ]),
    ("👁️ Computer Vision, Tracking & Edge AI", [
        "yolo", "vehicle", "license_plate", "parking", "football", "social-distance",
        "instance-segmentation", "caltech", "gaze", "sign-lang", "activity_recognition", "digit_counting", "products-10k"
    ]),
    ("💬 RAG, LLMs & Conversational AI", [
        "rag", "chatbot", "sql", "ats", "application-tracking", "research_components"
    ]),
    ("📊 Machine Learning, Data Science & Hackathons", []),
]


def fetch_repos() -> list[dict]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Abdul-Insighht-Profile-Updater",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    repos: list[dict] = []
    page = 1
    while True:
        url = f"https://api.github.com/users/{USERNAME}/repos?type=owner&per_page=100&sort=updated&page={page}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            batch = json.loads(resp.read().decode("utf-8"))
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return [r for r in repos if not r.get("archived") and r["name"].lower() != USERNAME.lower()]


def classify_repo(repo: dict) -> str:
    haystack = " ".join([
        repo.get("name", ""),
        repo.get("description") or "",
        " ".join(repo.get("topics") or []),
    ]).lower()
    for cat_name, keywords in CATEGORIES[:-1]:
        if any(kw in haystack for kw in keywords):
            return cat_name
    return CATEGORIES[-1][0]


def render_directory(repos: list[dict]) -> str:
    grouped: dict[str, list[dict]] = {cat: [] for cat, _ in CATEGORIES}
    for r in repos:
        grouped[classify_repo(r)].append(r)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [
        f"<sub>Automatically synced with all **{len(repos)} public repositories** on `{USERNAME}` (Last updated: `{now} UTC`).</sub>",
        "",
    ]

    for cat, _ in CATEGORIES:
        items = sorted(grouped[cat], key=lambda x: x.get("updated_at", ""), reverse=True)
        if not items:
            continue
        lines.append(f"<details>")
        lines.append(f"<summary><strong>{cat} ({len(items)})</strong></summary>")
        lines.append("")
        lines.append("| Repository | Description | Stack |")
        lines.append("|---|---|---|")
        for r in items:
            name = r["name"]
            url = r["html_url"]
            desc = (r.get("description") or "Code-verified AI/ML repository.").replace("|", "\\|").strip()
            if len(desc) > 120:
                desc = desc[:117].rstrip() + "..."
            lang = r.get("language") or "Python"
            lines.append(f"| [**{name}**]({url}) | {desc} | `{lang}` |")
        lines.append("")
        lines.append("</details>")
        lines.append("")

    return "\n".join(lines).rstrip()


def main() -> None:
    readme = README_PATH.read_text(encoding="utf-8")
    if START_MARKER not in readme or END_MARKER not in readme:
        raise RuntimeError("Missing REPOS:START / REPOS:END markers in README.md")

    repos = fetch_repos()
    directory_md = render_directory(repos)
    pattern = re.compile(rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}", re.DOTALL)
    updated = pattern.sub(f"{START_MARKER}\n{directory_md}\n{END_MARKER}", readme)

    if updated != readme:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated README.md with {len(repos)} repositories.")
    else:
        print("README.md already up to date.")


if __name__ == "__main__":
    main()
