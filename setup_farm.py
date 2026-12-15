"""Local Supabase account setup. No admin API calls, sign-ups, SMS or database writes."""
import argparse
import base64
import getpass
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import httpx
from dotenv import dotenv_values
from backend.history import db_headers

ROOT = Path(__file__).resolve().parent
BACK = ROOT / 'backend/.env'
WEB = ROOT / 'frontend/.env'


def validate(url, public, private):
    if not re.fullmatch(r'https://[a-z0-9-]+\.supabase\.co', url):
        raise ValueError("Enter the hosted project URL only, e.g. https://projectref.supabase.co")
    for key, prefix, role in [(public,'sb_publishable_', 'anon'),(private,'sb_secret_', 'service_role')]:
        if re.fullmatch(prefix+r'[a-zA-Z0-9_-]+',key):
            continue
        try:
            _, payload, _ = key.split('.')
            claims = json.loads(base64.urlsafe_b64decode(payload+'==='))
            if claims.get('role') == role and claims.get('ref') == url.split('/')[2].split('.')[0]:
                continue
        except (ValueError, TypeError, AttributeError):
            pass
        raise ValueError(f"Expected {prefix}... or the project's legacy {role} JWT.")


def verify(url, public, private):
    validate(url, public, private)
    with httpx.Client(timeout=12, follow_redirects=False) as client:
        res = client.get(url+'/auth/v1/settings',headers={'apikey':public})
        if not res.is_success:
            raise ValueError(f'Auth settings check failed ({res.status_code}). Check project URL and publishable key.')
        settings = res.json()
        if not settings.get('external',{}).get('phone'):
            raise ValueError('Enable Phone in Authentication > Providers, save, then rerun.')
        if settings.get('disable_signup'):
            print('New signups are disabled. Existing users only.')
        if settings.get('phone_autoconfirm'):
            print('Check that phone confirmations are enabled before using real accounts.')
        for table, columns in [
            ('mandimind_history','id,user_id,owner_hash,summary,created_at'),
            ('farmer_profiles','user_id,farmer_name,preferred_language,district,village,latitude,longitude,location_consent,updated_at')
        ]:
            params = {'select':columns,'limit':0}
            res = client.get(url+'/rest/v1/'+table,params=params,headers=db_headers(private))
            if not res.is_success:
                raise ValueError(f'{table} check failed ({res.status_code}). Check backend key, schema and grants.')
            anon = client.get(url+'/rest/v1/'+table,params=params,headers={'apikey':public})
            if anon.status_code not in (401,403):
                raise ValueError(f'{table}: expected direct anonymous access to be denied. Review grants and RLS.')
    print('Phone provider enabled. Table and anonymous-access checks passed. SMS and writes are still untested.')


def update(path, values):
    text = path.read_text(encoding='utf-8-sig') if path.exists() else ''
    for name,value in values.items():
        pattern = rf'(?m)^\s*(?:export\s+)?{name}\s*=.*$'
        text = re.sub(pattern,'',text)
        text = text.rstrip()+'\n'+name+'='+value+'\n'
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False,encoding='utf-8') as f:
        f.write(text.lstrip('\n'))
    try:
        os.replace(f.name,path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true',help='Read current .env files without editing.')
    args = parser.parse_args()
    b,w = dotenv_values(BACK),dotenv_values(WEB)
    if args.check:
        url = (b.get('SUPABASE_URL') or '').rstrip('/')
        public = w.get('VITE_SUPABASE_PUBLISHABLE_KEY') or ''
        private = b.get('SUPABASE_SECRET_KEY') or b.get('SUPABASE_SERVICE_ROLE_KEY') or ''
        if url != (w.get('VITE_SUPABASE_URL') or '').rstrip('/') or b.get('SUPABASE_PUBLISHABLE_KEY') not in ('', None,public):
            raise ValueError('Backend and frontend project settings differ. Rerun without --check.')
        if any((b.get(k) or '').lower()!='true' for k in ('ENABLE_PERSISTENCE','ENABLE_AUTH')):
            raise ValueError('Enable both account flags. Rerun without --check.')
    else:
        if not sys.stdin.isatty():
            raise ValueError('Use an interactive terminal for hidden key entry.')
        url = input('Supabase project URL: ').strip().rstrip('/')
        public = getpass.getpass('Publishable key (hidden): ').strip()
        private = getpass.getpass('Secret key or legacy service_role key (hidden): ').strip()
    verify(url,public,private)
    if not args.check:
        update(BACK,dict(SUPABASE_URL=url,SUPABASE_PUBLISHABLE_KEY=public,
                         SUPABASE_SECRET_KEY=private, SUPABASE_SERVICE_ROLE_KEY='',
                         ENABLE_AUTH='true',ENABLE_PERSISTENCE='true'))
        update(WEB,dict(VITE_SUPABASE_URL=url,VITE_SUPABASE_PUBLISHABLE_KEY=public))
        print('Updated backend/.env and frontend/.env. Restart both servers.')
    print('If settings differ at runtime, check environment overrides and frontend/.env.local.')


if __name__=='__main__':
    try:
        main()
    except (httpx.HTTPError,OSError) as err:
        sys.exit('Connection or local file error: '+type(err).__name__+'. Check network and file access.')
    except (ValueError,EOFError) as err:
        sys.exit(str(err))
