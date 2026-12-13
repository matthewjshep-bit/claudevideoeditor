#!/usr/bin/env python3
"""Upload finished videos to YouTube with full metadata, scheduled, from a publish manifest.

  ~/.local/venvs/publish/bin/python scripts/publish_youtube.py auth            # one-time browser sign-in
  ~/.local/venvs/publish/bin/python scripts/publish_youtube.py whoami          # which channel the token posts to
  ~/.local/venvs/publish/bin/python scripts/publish_youtube.py upload <manifest.json> [--only key] [--dry-run]

Manifest (one per episode, e.g. projects/<series>/<ep>/publish.json):
  {"videos": [{"key": "longform", "file": "exports/youtube/x.mp4", "title": "...", "description": "...",
               "tags": ["..."], "category": "27", "publish_at": "2026-12-14T17:00:00-08:00",
               "thumbnail": "exports/youtube/thumb.png", "captions": "exports/youtube/x.srt",
               "synthetic": false, "made_for_kids": false, "playlist": "PL..."}]}
Paths are relative to the manifest. publish_at given -> uploaded private and scheduled; omitted -> private.
Each upload's video id is written back into the manifest ("video_id"), so re-running never uploads twice.

Credentials live outside the repo: ~/.config/youtube/client_secret.json (Google Cloud "Desktop app" OAuth client)
and ~/.config/youtube/token.json (written by `auth`). Never commit either.
Until the Google Cloud project passes YouTube's API audit, YouTube locks API uploads to private: schedule them in
Studio by hand (one click each) until then. Custom thumbnails need a phone-verified channel.
"""
import os, sys, json, time, argparse

CFG = os.path.expanduser('~/.config/youtube')
SECRET, TOKEN = os.path.join(CFG, 'client_secret.json'), os.path.join(CFG, 'token.json')
SCOPES = ['https://www.googleapis.com/auth/youtube.upload', 'https://www.googleapis.com/auth/youtube.force-ssl']

def creds(interactive=False):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    c = Credentials.from_authorized_user_file(TOKEN, SCOPES) if os.path.exists(TOKEN) else None
    if c and c.expired and c.refresh_token:
        c.refresh(Request())
    if not c or not c.valid:
        if not interactive: raise SystemExit('Not signed in: run  publish_youtube.py auth')
        if not os.path.exists(SECRET): raise SystemExit(f'Missing {SECRET}: download the Desktop OAuth client JSON there')
        from google_auth_oauthlib.flow import InstalledAppFlow
        c = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES).run_local_server(port=0, prompt='select_account consent', open_browser=False,
            authorization_prompt_message='OPEN THIS LINK in the browser where the channel account is signed in:\n{url}\n')
    os.makedirs(CFG, exist_ok=True)
    fd = os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f: f.write(c.to_json())
    return c

def yt(interactive=False):
    from googleapiclient.discovery import build
    return build('youtube', 'v3', credentials=creds(interactive), cache_discovery=False)

def whoami(api):
    r = api.channels().list(part='snippet', mine=True).execute()
    for ch in r.get('items', []): print(f"{ch['snippet']['title']}  (channel id {ch['id']})")
    if not r.get('items'): print('This Google account has no YouTube channel.')

def upload_one(api, v, base, dry):
    from googleapiclient.http import MediaFileUpload
    path = os.path.join(base, v['file'])
    if not os.path.exists(path): raise SystemExit(f"{v['key']}: missing {path}")
    status = {'privacyStatus': 'private', 'selfDeclaredMadeForKids': bool(v.get('made_for_kids', False)),
              'containsSyntheticMedia': bool(v.get('synthetic', False))}
    if v.get('publish_at'): status['publishAt'] = v['publish_at']
    body = {'snippet': {'title': v['title'][:100], 'description': v['description'][:5000], 'tags': v.get('tags', []),
                        'categoryId': str(v.get('category', '27')), 'defaultLanguage': 'en', 'defaultAudioLanguage': 'en'},
            'status': status}
    mb = os.path.getsize(path) / 1e6
    print(f"{v['key']}: {os.path.basename(path)} ({mb:.0f} MB) -> \"{body['snippet']['title']}\""
          f" {'scheduled ' + v['publish_at'] if v.get('publish_at') else 'private'}")
    if dry: return None
    req = api.videos().insert(part='snippet,status', body=body,
                              media_body=MediaFileUpload(path, chunksize=16 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        try:
            st, resp = req.next_chunk()
            if st: print(f'  {st.progress() * 100:.0f}%', flush=True)
        except Exception as e:  # transient network / 5xx: back off and resume the same session
            print(f'  retrying after error: {e}', flush=True); time.sleep(10)
    vid = resp['id']; print(f'  uploaded: https://youtu.be/{vid}  (status: {resp["status"].get("privacyStatus")})')
    if v.get('thumbnail'):
        try: api.thumbnails().set(videoId=vid, media_body=MediaFileUpload(os.path.join(base, v['thumbnail']))).execute(); print('  thumbnail set')
        except Exception as e: print(f'  thumbnail skipped ({e}); the channel may need phone verification')
    if v.get('captions'):
        try:
            api.captions().insert(part='snippet', body={'snippet': {'videoId': vid, 'language': 'en', 'name': 'English'}},
                                  media_body=MediaFileUpload(os.path.join(base, v['captions']))).execute(); print('  captions added')
        except Exception as e: print(f'  captions skipped ({e})')
    if v.get('playlist'):
        api.playlistItems().insert(part='snippet', body={'snippet': {'playlistId': v['playlist'],
                                   'resourceId': {'kind': 'youtube#video', 'videoId': vid}}}).execute(); print('  added to playlist')
    return vid

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['auth', 'whoami', 'upload'])
    ap.add_argument('manifest', nargs='?'); ap.add_argument('--only'); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'auth':  # always a fresh sign-in: a saved token would silently reuse the previous account
        if os.path.exists(TOKEN): os.remove(TOKEN)
        whoami(yt(interactive=True)); return
    if a.cmd == 'whoami': whoami(yt()); return
    m = json.load(open(a.manifest)); base = os.path.dirname(os.path.abspath(a.manifest))
    api = None if a.dry_run else yt()
    for v in m['videos']:
        if a.only and v['key'] != a.only: continue
        if v.get('video_id'): print(f"{v['key']}: already uploaded (https://youtu.be/{v['video_id']}), skipping"); continue
        vid = upload_one(api, v, base, a.dry_run)
        if vid:
            v['video_id'] = vid; json.dump(m, open(a.manifest, 'w'), indent=1, ensure_ascii=False)

if __name__ == '__main__':
    main()
