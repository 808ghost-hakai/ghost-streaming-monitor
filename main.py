import os, json, shutil, subprocess, tempfile
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from psycopg import connect

app = FastAPI(title='808 Ghost Streaming Monitor Cloud', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=os.getenv('CORS_ORIGINS','*').split(','), allow_credentials=False, allow_methods=['GET','POST','OPTIONS'], allow_headers=['*'])
DATABASE_URL = os.getenv('DATABASE_URL')
API_KEY = os.getenv('GHOST_API_KEY')
FPCALC = os.getenv('FPCALC_PATH') or shutil.which('fpcalc')


def db():
    if not DATABASE_URL:
        raise HTTPException(503, 'DATABASE_URL non configurée')
    return connect(DATABASE_URL, sslmode='require')


def auth(x_api_key: Optional[str]):
    if not API_KEY:
        raise HTTPException(503, 'GHOST_API_KEY non configurée')
    if x_api_key != API_KEY:
        raise HTTPException(401, 'Clé API invalide')


def make_fingerprint(path: str):
    if not FPCALC:
        raise RuntimeError('fpcalc introuvable sur le serveur')
    p = subprocess.run([FPCALC, '-json', path], capture_output=True, text=True, timeout=240)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout or 'Erreur fpcalc')[-1000:])
    data = json.loads(p.stdout)
    if not data.get('fingerprint'):
        raise RuntimeError('Empreinte audio vide')
    return int(float(data.get('duration', 0))), data['fingerprint']


@app.on_event('startup')
def startup():
    if DATABASE_URL:
        with db() as conn, conn.cursor() as cur:
            cur.execute('''CREATE TABLE IF NOT EXISTS beats (
                id BIGSERIAL PRIMARY KEY,
                beat_id TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                artist TEXT DEFAULT \'808 Ghost\',
                duration INTEGER NOT NULL,
                fingerprint TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )''')


@app.get('/')
def root():
    return {'service':'808 Ghost Streaming Monitor Cloud','status':'online','version':'0.1.0'}


@app.get('/api/health')
def health():
    return {'ok': True, 'fpcalc': bool(FPCALC), 'database_configured': bool(DATABASE_URL)}


@app.post('/api/beats/register')
async def register_beat(file: UploadFile = File(...), beat_id: str = Form(...), title: str = Form(...), artist: str = Form('808 Ghost'), x_api_key: Optional[str] = Header(None)):
    auth(x_api_key)
    suffix = Path(file.filename or 'upload.wav').suffix or '.wav'
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        temp_path = tmp.name
    try:
        duration, fingerprint = make_fingerprint(temp_path)
    except Exception as e:
        raise HTTPException(400, str(e))
    finally:
        Path(temp_path).unlink(missing_ok=True)
    with db() as conn, conn.cursor() as cur:
        cur.execute('''INSERT INTO beats (beat_id,title,artist,duration,fingerprint)
          VALUES (%s,%s,%s,%s,%s)
          ON CONFLICT (beat_id) DO UPDATE SET title=EXCLUDED.title, artist=EXCLUDED.artist,
          duration=EXCLUDED.duration, fingerprint=EXCLUDED.fingerprint''',
          (beat_id, title, artist, duration, fingerprint))
    return {'ok':True,'beat_id':beat_id,'title':title,'duration':duration,'message':'Empreinte enregistrée dans la base cloud.'}


@app.get('/api/beats')
def list_beats(x_api_key: Optional[str] = Header(None)):
    auth(x_api_key)
    with db() as conn, conn.cursor() as cur:
        cur.execute('SELECT beat_id,title,artist,duration,created_at FROM beats ORDER BY created_at DESC')
        rows = cur.fetchall()
    return {'beats':[{'beat_id':r[0],'title':r[1],'artist':r[2],'duration':r[3],'created_at':r[4].isoformat()} for r in rows]}
