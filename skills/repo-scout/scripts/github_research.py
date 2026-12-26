#!/usr/bin/env python3
"""Read-only GitHub REST discovery and audit. Python >= 3.10, no dependencies."""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UTC = dt.timezone.utc
BASE = "https://api.github.com"
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def iso(t):
    return t.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_date(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC)
    except (ValueError, TypeError, AttributeError):
        return None


def normalize_repo(name):
    name = name.strip().removeprefix("https://github.com/").rstrip("/").removesuffix(".git")
    if not REPO_RE.fullmatch(name) or any(x in (".", "..") for x in name.split("/")):
        raise ValueError(f"Expected owner/repo or GitHub repo URL: {name}")
    return name


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(f"GitHub API {status}: {message}")
        self.status = status


class GitHub:
    def __init__(self, token=None):
        self.token = token
        self.requests = 0

    def get(self, path, **params):
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("Only GitHub API paths allowed")
        url = BASE + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"Accept": "application/vnd.github+json",
                   "User-Agent": "repo-scout/1.0", "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        req = urllib.request.Request(url, headers=headers)
        self.requests += 1
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.load(resp)
                return data, resp.headers.get("Link", "")
        except urllib.error.HTTPError as e:
            hint = "Rate limit or access restriction; check authorization" if e.code in (403, 429) else "Request failed or resource unavailable"
            raise ApiError(e.code, hint) from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            raise ApiError("network", "Network unavailable or invalid response") from None


def has_next(link):
    return 'rel="next"' in (link or "")


def get_commit_date(commit):
    return parse_date((commit.get("commit") or {}).get("committer", {}).get("date"))


def commit_identity(commit):
    when = get_commit_date(commit)
    return {"sha": commit.get("sha"), "committer_date": iso(when) if when else None,
            "url": commit.get("html_url")}


def collect_activity(client, repo, branch, now, max_pages):
    results = {}
    cutoff = now - dt.timedelta(days=90)
    complete = True
    error = None
    pages = 0
    for page in range(1, max_pages + 1):
        try:
            rows, link = client.get(f"/repos/{repo}/commits", sha=branch, since=iso(cutoff),
                                    until=iso(now), per_page=100, page=page)
        except ApiError as e:
            complete, error = False, str(e)
            break
        if not isinstance(rows, list):
            complete, error = False, "Unexpected commits response"
            break
        pages += 1
        for row in rows:
            sha = row.get("sha")
            when = get_commit_date(row)
            if not sha or when is None:
                complete = False
                error = "At least one commit lacks SHA or a valid committer date"
                continue
            if cutoff <= when <= now:
                results[sha] = when
        if not has_next(link):
            break
        if page == max_pages:
            complete = False
    windows = {}
    for days in (30, 90):
        values = [t for t in results.values() if now - dt.timedelta(days=days) <= t <= now]
        windows[str(days)] = {"commits": len(values) if pages else None,
                              "active_days_utc": len({t.date() for t in values}) if pages else None,
                              "complete": complete and pages > 0,
                              "interpretation": "exact within returned default-branch history" if complete and pages else "lower bound or unavailable"}
    return {"branch": branch, "as_of_utc": iso(now), "date_field": "commit.committer.date",
            "pages_read": pages, "windows": windows, "error": error,
            "source": f"https://github.com/{repo}/commits/{urllib.parse.quote(branch, safe='')}/"}


def technical_signal(files):
    """Conservative path heuristic; not proof of behavior or quality."""
    if not files:
        return "unknown"
    names = [f.get("filename", "").lower() for f in files]
    if not all(names):
        return "unknown"
    def doc_only(p):
        base = p.rsplit("/", 1)[-1]
        return (p.startswith("docs/") or base.startswith(("readme", "license", "changelog", "notice", "contributing"))
                or base.endswith((".md", ".rst", ".adoc")))
    return "documentation_or_license_only" if all(doc_only(p) for p in names) else "technical_candidate_review_files"


def inspect_recent(client, repo, branch, max_inspect, head_detail=None):
    if max_inspect == 0:
        return {"inspected": [], "note": "Disabled"}
    inspected = []
    error = None
    try:
        rows, _ = client.get(f"/repos/{repo}/commits", sha=branch, per_page=max_inspect, page=1)
        for row in rows[:max_inspect]:
            sha = row.get("sha")
            detail = head_detail if head_detail and head_detail.get("sha") == sha else None
            if detail is None:
                detail, _ = client.get(f"/repos/{repo}/commits/{sha}")
            files = detail.get("files", [])
            inspected.append({**commit_identity(row), "signal": technical_signal(files),
                              "files_sample": [f.get("filename") for f in files[:12]]})
    except (ApiError, TypeError) as e:
        error = str(e)
    return {"inspected": inspected, "error": error,
            "note": "Path-based heuristic; only inspected commits, not verified last technical update. Inspect actual diffs."}


def audit(client, name, now, max_pages=5, inspect=3):
    slug = normalize_repo(name)
    repo, _ = client.get("/repos/" + slug)
    canonical = repo.get("full_name") or slug
    branch = repo.get("default_branch")
    data = {"repository": canonical, "url": repo.get("html_url"), "as_of_utc": iso(now),
            "created_at": repo.get("created_at"), "updated_at_metadata": repo.get("updated_at"),
            "pushed_at": repo.get("pushed_at"), "default_branch": branch,
            "first_publication": None, "first_publication_note": "GitHub created_at is not proof of public release; verify earliest public release separately",
            "stars": repo.get("stargazers_count"), "forks": repo.get("forks_count"),
            "open_issues_including_possible_pr": repo.get("open_issues_count"),
            "archived": repo.get("archived"), "disabled": repo.get("disabled"),
            "private": repo.get("private"), "language": repo.get("language"),
            "license_spdx": (repo.get("license") or {}).get("spdx_id"),
            "sources": {"metadata": f"{BASE}/repos/{canonical}",
                        "readme": f"https://github.com/{canonical}"},
            "last_default_branch_commit": None, "latest_stable_release": None}
    head = None
    if branch:
        try:
            head, _ = client.get(f"/repos/{canonical}/commits/{urllib.parse.quote(branch, safe='')}")
            data["last_default_branch_commit"] = commit_identity(head)
        except ApiError as e:
            data["head_error"] = str(e)
        data["activity"] = collect_activity(client, canonical, branch, now, max_pages)
        data["recent_commit_inspection"] = inspect_recent(client, canonical, branch, inspect, head)
    try:
        rel, _ = client.get(f"/repos/{canonical}/releases/latest")
        data["latest_stable_release"] = {"tag": rel.get("tag_name"), "published_at": rel.get("published_at"),
                                         "url": rel.get("html_url")}
    except ApiError as e:
        data["release_note"] = "Latest stable release not verified (may be absent or inaccessible): " + str(e)
    if branch:
        # The initial commit predates public distribution in some projects.
        # It is evidence of history, never a proof of publication.
        try:
            rows, link = client.get(f"/repos/{canonical}/commits", sha=branch, per_page=1, page=1)
            pages = re.findall(r'<([^>]+)>; rel="last"', link or "")
            if pages:
                last_page = urllib.parse.parse_qs(urllib.parse.urlparse(pages[0]).query).get("page", [])
                if not last_page or not last_page[0].isdigit():
                    raise ApiError("pagination", "Oldest commit page not available")
                rows, last_link = client.get(f"/repos/{canonical}/commits", sha=branch, per_page=1, page=int(last_page[0]))
                if has_next(last_link):
                    raise ApiError("pagination", "Oldest commit page not confirmed")
            elif has_next(link):
                raise ApiError("pagination", "Oldest commit page not available")
            data["oldest_default_branch_commit"] = commit_identity(rows[-1]) if rows else None
        except ApiError as e:
            data["oldest_commit_note"] = str(e)
    try:
        # Up to 3 pages of visible published releases; if pagination remains,
        # the oldest retrieved release is only historical evidence.
        published = []
        complete = True
        for rp in range(1, 4):
            releases, link = client.get(f"/repos/{canonical}/releases", per_page=100, page=rp)
            published.extend(r for r in releases if not r.get("draft") and parse_date(r.get("published_at")))
            if not has_next(link):
                break
            if rp == 3:
                complete = False
        earliest = min(published, key=lambda r: parse_date(r["published_at"])) if published else None
        data["earliest_visible_release"] = {"tag": earliest.get("tag_name"), "published_at": earliest.get("published_at"),
                                            "url": earliest.get("html_url")} if earliest else None
        data["release_history_complete"] = complete
        data["release_history_note"] = "Earliest visible published release, not proof of first public availability; deleted or private history may be absent."
    except ApiError as e:
        data["release_history_note"] = str(e)
    return data


def search(client, queries, limit):
    total = {}
    batches = []
    for query in queries:
        try:
            data, _ = client.get("/search/repositories", q=query, per_page=limit, page=1)
            rows = data.get("items", [])
            batches.append({"query": query, "total_count": data.get("total_count"),
                            "incomplete_results": data.get("incomplete_results"), "returned": len(rows)})
            for row in rows:
                key = row.get("full_name")
                if not key:
                    continue
                total[key.lower()] = {"repo": key, "url": row.get("html_url"), "description": row.get("description"),
                                      "stars": row.get("stargazers_count"), "archived": row.get("archived"),
                                      "pushed_at": row.get("pushed_at")}
        except ApiError as e:
            batches.append({"query": query, "error": str(e)})
    return {"queries": batches, "candidates": list(total.values()),
            "note": "GitHub relevance search, not a ranking. Search first page only; audit candidates."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    s = sub.add_parser("search")
    s.add_argument("--query", action="append", required=True, help="Query authored by agent; repeat for alternatives.")
    s.add_argument("--limit", type=int, default=15)
    a = sub.add_parser("audit")
    a.add_argument("repos", nargs="+")
    a.add_argument("--max-pages", type=int, default=5, help="Max 100-commit pages per repo in 90-day window")
    a.add_argument("--inspect", type=int, default=3, help="Recent commits to inspect for file-path signals (0 disables)")
    args = parser.parse_args()
    client = GitHub(os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN"))
    now = dt.datetime.now(UTC)
    if args.action == "search":
        if not 1 <= args.limit <= 100:
            parser.error("--limit must be 1..100")
        result = search(client, args.query, args.limit)
    else:
        if not 1 <= args.max_pages <= 25 or not 0 <= args.inspect <= 20:
            parser.error("--max-pages must be 1..25 and --inspect 0..20")
        result = {"repositories": []}
        for name in args.repos:
            try:
                result["repositories"].append(audit(client, name, now, args.max_pages, args.inspect))
            except (ApiError, ValueError) as e:
                result["repositories"].append({"repository": name, "error": str(e)})
    result["as_of_utc"] = iso(now)
    result["api_requests"] = client.requests
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
