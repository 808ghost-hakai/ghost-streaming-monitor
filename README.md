# 808 Ghost Streaming Monitor Cloud — starter

API cloud minimale : santé du service, empreinte Chromaprint et stockage des métadonnées/fingerprints dans PostgreSQL (Supabase).

## Déploiement Render
1. Ajouter tous les fichiers de ce dossier à la racine du dépôt GitHub `ghost-streaming-monitor`.
2. Sur Render, créer un **Blueprint** et sélectionner ce dépôt. Render lit `render.yaml`.
3. Dans Supabase, créer un projet puis copier la chaîne PostgreSQL de connexion (URI, mode SSL).
4. Dans Render > Environment, renseigner `DATABASE_URL` avec cette URI. `GHOST_API_KEY` est générée par Render.
5. Déployer puis tester `https://VOTRE-SERVICE.onrender.com/api/health`.

## Endpoints
- `GET /` : état général
- `GET /api/health` : vérifie le moteur et la configuration DB
- `POST /api/beats/register` : multipart form-data : `file`, `beat_id`, `title`, `artist` ; header `X-API-Key`
- `GET /api/beats` : liste des beats ; header `X-API-Key`

## Limites
Cette version stocke les empreintes, pas les fichiers audio. Elle ne scanne pas Spotify/Apple Music/Deezer et ne détecte pas automatiquement des usages sur ces catalogues. La recherche de correspondances externes nécessite des sources audio accessibles ou un fournisseur de reconnaissance/licence adapté. Ne publiez jamais la clé API ni la chaîne de connexion Supabase dans le dépôt.
