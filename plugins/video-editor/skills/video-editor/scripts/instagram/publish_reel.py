"""Publish Instagram Reels for several saved accounts. Standard library only.

Commands:
  list                                         show saved accounts
  add NAME --user-id ID --token-env VAR        save or update an account (never takes the token itself)
  check NAME                                   read-only test of one account
  publish NAME --video URL --caption-file F    dry run; add --confirm to post

Tokens live in Windows user environment variables. Account names and IDs live in
~/.instagram-publish/accounts.json. Successful posts are logged in posts.jsonl beside it.
"""

import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HOME = Path.home() / ".instagram-publish"
ACCOUNTS = HOME / "accounts.json"
LOG = HOME / "posts.jsonl"
VERSION = "v21.0"


def load_accounts():
    if not ACCOUNTS.exists():
        return {}
    return json.loads(ACCOUNTS.read_text(encoding="utf-8-sig"))


def read_env(name):
    """Prefer the saved Windows user variable, so a new value works without restarting the shell."""
    if os.name == "nt":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                value = winreg.QueryValueEx(key, name)[0]
                if value:
                    return value.strip()
        except OSError:
            pass
    return (os.environ.get(name) or "").strip()


class Account:
    def __init__(self, name):
        accounts = load_accounts()
        if name not in accounts:
            sys.exit(f"No account called '{name}'. Saved: {', '.join(accounts) or 'none'}")
        entry = accounts[name]
        self.name = name
        self.user_id = entry["user_id"]
        self.token_env = entry["token_env"]
        self.token = read_env(self.token_env)
        if not self.token:
            sys.exit(f"The variable {self.token_env} is empty. The user needs to save the token on this PC.")
        # Instagram-login tokens and Facebook-login tokens are served by different hosts.
        host = "graph.instagram.com" if self.token.startswith("IG") else "graph.facebook.com"
        self.base = f"https://{host}/{VERSION}"

    def call(self, path, params=None, post=False):
        url = f"{self.base}/{path}"
        data = None
        if params:
            encoded = urllib.parse.urlencode(params)
            if post:
                data = encoded.encode()
            else:
                url += "?" + encoded
        # The token goes in a header so that it never appears in a URL or an error message.
        request = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {self.token}"})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as error:
            body = error.read().decode(errors="replace")
            raise RuntimeError(f"HTTP {error.code}: {self.redact(body)}") from None
        except (urllib.error.URLError, TimeoutError) as error:
            raise RuntimeError(f"Network problem: {self.redact(str(error))}") from None

    def redact(self, text):
        text = text.replace(self.token, "[redacted]")
        return re.sub(r"\b(EAA|IG)[A-Za-z0-9_\-]{20,}", "[redacted]", text)

    def verify(self):
        info = self.call(self.user_id, {"fields": "username"})
        quota = self.call(f"{self.user_id}/content_publishing_limit")
        used = (quota.get("data") or [{}])[0].get("quota_usage")
        return info.get("username"), used


def direct_url(link):
    """Turn a Google Drive share link into a direct download link; leave other links alone."""
    parsed = urllib.parse.urlparse(link)
    if parsed.netloc == "drive.google.com":
        match = re.search(r"/file/d/([A-Za-z0-9_-]+)", parsed.path)
        file_id = match.group(1) if match else urllib.parse.parse_qs(parsed.query).get("id", [None])[0]
        if not file_id:
            sys.exit("That Drive link does not point to a single file. Use the file's share link, not a folder.")
        return f"https://drive.google.com/uc?export=download&id={file_id}"
    return link


def check_video(url):
    """Confirm the link is public and really serves a video, as Instagram will fetch it."""
    if not url.startswith("https://"):
        sys.exit("The video needs a public https link. A file path on this PC will not work.")
    try:
        with urllib.request.urlopen(urllib.request.Request(url), timeout=60) as response:
            kind = response.headers.get("Content-Type", "")
            size = response.headers.get("Content-Length")
    except (urllib.error.URLError, TimeoutError) as error:
        sys.exit(f"The video link could not be opened: {error}")
    if not (kind.startswith("video/") or kind == "application/octet-stream"):
        sys.exit(f"The link returns '{kind}', not a video. Check that it is shared with anyone who has the link.")
    return kind, size


def earlier_posts(account, url, fmt):
    if not LOG.exists():
        return []
    rows = [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if r["account"] == account and r["video"] == url and r.get("format", "reel") == fmt]


def cmd_list(_):
    accounts = load_accounts()
    if not accounts:
        print("No accounts saved.")
    for name, entry in accounts.items():
        state = "token saved" if read_env(entry["token_env"]) else "TOKEN MISSING"
        print(f"{name}: id {entry['user_id']}, variable {entry['token_env']} ({state})")


def cmd_add(args):
    if not args.user_id.isdigit():
        sys.exit("The account ID is a number, not the @username.")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,60}", args.token_env):
        sys.exit("--token-env takes the NAME of a variable, such as IG_NAME_TOKEN, never the token.")
    if args.token_env.startswith(("EAA", "IGAA", "IGQ")):
        sys.exit("That looks like a token. Pass the variable name instead, and replace the token.")
    accounts = load_accounts()
    accounts[args.name] = {"user_id": args.user_id, "token_env": args.token_env}
    HOME.mkdir(exist_ok=True)
    ACCOUNTS.write_text(json.dumps(accounts, indent=2), encoding="utf-8")
    print(f"Saved '{args.name}'.")


def cmd_check(args):
    account = Account(args.name)
    username, used = account.verify()
    print(f"OK: @{username} (id {account.user_id}); publishing quota used: {used}")


def cmd_publish(args):
    account = Account(args.name)
    caption = Path(args.caption_file).read_text(encoding="utf-8-sig").strip() if args.caption_file else args.caption
    url = direct_url(args.video)
    kind, size = check_video(url)
    username, used = account.verify()
    print(f"Account: @{username}")
    print(f"Video:   {url} ({kind}, {size or 'unknown'} bytes)")
    formats = ["story"] if args.story_only else ["reel", "story"] if args.story else ["reel"]
    print(f"Posting as: {' and '.join(formats)}")
    if "reel" in formats:
        print(f"Caption: {caption}")
    if "story" in formats:
        print("Story: the video only, with no caption, link or stickers; it disappears after 24 hours.")
    blocked = False
    for fmt in formats:
        repeats = earlier_posts(account.name, url, fmt)
        if repeats:
            blocked = True
            print(f"Already posted as a {fmt}: {repeats[-1].get('permalink')} on {repeats[-1]['time']}")
    if not args.confirm:
        print("Dry run: nothing posted.")
        return
    if blocked and not args.allow_repeat:
        sys.exit("Not posting a repeat. Use --allow-repeat only if the user asked for a second post.")

    for fmt in formats:
        post(account, fmt, url, caption)


def post(account, fmt, url, caption):
    params = {"media_type": "REELS", "video_url": url, "caption": caption}
    if fmt == "story":
        params = {"media_type": "STORIES", "video_url": url}
    print(f"--- {fmt}", flush=True)
    container = account.call(f"{account.user_id}/media", params, post=True)["id"]
    print(f"Container: {container}", flush=True)
    for _ in range(60):
        status = account.call(container, {"fields": "status_code,status"})
        print(f"Processing: {status.get('status_code')}", flush=True)
        if status.get("status_code") == "FINISHED":
            break
        if status.get("status_code") in ("ERROR", "EXPIRED"):
            sys.exit(f"Instagram could not process the video. Nothing posted. {status.get('status')}")
        time.sleep(10)
    else:
        sys.exit("Timed out while processing. Nothing posted.")

    try:
        media_id = account.call(f"{account.user_id}/media_publish", {"creation_id": container}, post=True)["id"]
    except RuntimeError as error:
        sys.exit(f"{error}\nThe post may or may not have gone out. Check the profile before trying again.")

    row = {
        "time": datetime.datetime.now().isoformat(timespec="seconds"),
        "account": account.name,
        "format": fmt,
        "video": url,
        "media_id": media_id,
        "permalink": None,
    }
    try:
        row["permalink"] = account.call(media_id, {"fields": "permalink"}).get("permalink")
    except RuntimeError as error:
        print(f"Posted, but the link lookup failed: {error}")
    HOME.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Published. Media ID: {media_id}")
    print(f"Link: {row['permalink']}")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Publish Instagram Reels for saved accounts.")
    commands = parser.add_subparsers(required=True)
    commands.add_parser("list").set_defaults(run=cmd_list)
    add = commands.add_parser("add")
    add.add_argument("name")
    add.add_argument("--user-id", required=True)
    add.add_argument("--token-env", required=True)
    add.set_defaults(run=cmd_add)
    check = commands.add_parser("check")
    check.add_argument("name")
    check.set_defaults(run=cmd_check)
    publish = commands.add_parser("publish")
    publish.add_argument("name")
    publish.add_argument("--video", required=True)
    text = publish.add_mutually_exclusive_group(required=True)
    text.add_argument("--caption")
    text.add_argument("--caption-file")
    publish.add_argument("--confirm", action="store_true")
    publish.add_argument("--allow-repeat", action="store_true")
    story = publish.add_mutually_exclusive_group()
    story.add_argument("--story", action="store_true", help="post the Reel and then the same video as a Story")
    story.add_argument("--story-only", action="store_true", help="post only the Story")
    publish.set_defaults(run=cmd_publish)
    args = parser.parse_args()
    try:
        args.run(args)
    except RuntimeError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
