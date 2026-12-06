# Partitura PWA 🎵

Site (PWA) onde você envia uma música em WAV ou MP3, ela é separada em canais (vocal, bateria, baixo e outros) e, clicando em cada canal, você gera a partitura daquele instrumento.

> Feito para o Romulo: upload → separação → partitura, com banco de dados e login de administrador. Pronto para hospedar grátis para testar.

## O que a v1 faz

- **Upload:** arrastar WAV/MP3 (limite 50 MB na v1), com progresso.
- **Separação:** IA Demucs (`htdemucs`) — 4 canais: **Vocal, Bateria, Baixo, Outros**. Roda em segundo plano; o status vai de `pending` → `processing` → `done`/`failed`.
- **Canais:** cada canal tem player próprio (tocar/pausar, volume, solo/mudo) e botão para baixar o WAV do canal.
- **Partitura:** clique num canal → transcrição (Basic Pitch) → MIDI → MusicXML → partitura renderizada na tela (VexFlow via CDN) e botões para baixar MusicXML e PDF.
- **Banco de dados:** usuários, músicas, canais e partituras salvos. SQLite por padrão para teste local; Postgres (Supabase) em produção via `DATABASE_URL`.
- **Login:** JWT + bcrypt, papéis `user` e `admin`. O admin lista usuários/músicas e apaga músicas.
- **PWA:** instalável no celular, manifest + service worker (a tela da partitura fica disponível offline depois de aberta).

## Login de administrador (teste local)

- **E-mail:** `admin@partitura.app`
- **Senha:** `change-me-on-first-login`

> ⚠️ **Troque essa senha no primeiro login em produção.** Ela é só uma semente para teste local. Veja `docs/DEPLOY.md`.

## Como rodar localmente

### 1. Backend (Python)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

O backend sobe em `http://localhost:8000`. Documentação da API em `http://localhost:8000/docs`.

> Na primeira separação, o Demucs baixa o modelo (algumas centenas de MB). É pesado — não rode separação completa sem tempo e disco. Os testes não baixam modelo nenhum.

### 2. Frontend (PWA, estático)

```bash
cd frontend
python3 -m http.server 5173
```

Abra `http://localhost:5173`. Na tela de login, o campo "URL da API" já vem com `http://localhost:8000` — troque pela URL do backend quando for testar hospedado.

### 3. Testar com uma música curta

1. Faça login como admin (acima) ou crie uma conta.
2. Em **Enviar música**, escolha um WAV/MP3 curto — **1 a 2 minutos** para testar.
3. Aguarde o status ficar `done` (no PC local leva minutos; no plano gratuito, mais ainda).
4. Abra a música: toque cada canal (Vocal, Bateria, Baixo, Outros).
5. Clique em **Ver partitura** num canal → a partitura aparece. Baixe o MusicXML ou o PDF.

## Arquitetura (texto)

```
frontend/ (PWA estático: HTML/CSS/JS + VexFlow)
    │  REST + JWT
    ▼
backend/ (FastAPI)
    ├── app/auth.py      JWT + bcrypt, papéis user/admin
    ├── app/db.py        SQLAlchemy (SQLite local / Postgres via DATABASE_URL)
    ├── app/models.py    User, Song, Stem, Score
    ├── app/routes/      auth, songs, stems, scores
    └── app/services/
        ├── separation.py    Demucs htdemucs, job em segundo plano
        ├── transcription.py Basic Pitch → MIDI → MusicXML
        └── sheet.py         serve MusicXML + exporta PDF
    └── uploads/ + storage/  (arquivos enviados, canais, partituras)
```

## Teste real (2026-12-06)

Separação e transcrição reais foram rodadas aqui com Demucs htdemucs e
Basic Pitch (ONNX) nas músicas do Romulo — ver
[test-real/TEST-REAL.md](test-real/TEST-REAL.md): Netinho (224 s, 387 s
de CPU, 416 notas no vocal) e Sonho de Palhaço (263 s, 331 s de CPU, 432
notas no vocal), com o vazamento por canal medido. O baixo foi o canal
mais limpo nos 3 testes; ainda vaza um pouco de voz na bateria e de
chimbal no vocal.

## Hospedar grátis para testar

Veja o passo a passo completo em [docs/DEPLOY.md](docs/DEPLOY.md): frontend no Vercel/Netlify (grátis), backend no Render (plano gratuito) ou Hugging Face Spaces (CPU grátis), banco no Supabase (Postgres gratuito). Sem credenciais aqui — tudo preparado para deploy em poucos cliques.

## O que a v1 NÃO faz

- **Sem separação em 6+ instrumentos ainda:** o Demucs `htdemucs` separa 4 canais (vocal, bateria, baixo, outros). Piano, guitarra e outros instrumentos caem em "Outros". Separar mais instrumentos é trabalho da v2.
- **Sem transcrição perfeita:** a transcrição é melhor para melodia/instrumento solo. Acordes densos e música cheia de instrumentos juntos geram notas erradas — a partitura precisa de revisão humana.
- **Sem GPU ao vivo:** a separação roda na CPU; no plano gratuito, demora minutos por música.
- **Sem edição da partitura no site:** a v1 mostra e exporta; editar nota por nota fica para a v2.
- **Plano gratuito dorme:** no Render gratuito o backend dorme quando ninguém usa e demora para acordar. Teste com músicas curtas primeiro.

## Estrutura

```
partitura_pwa/
  frontend/     PWA (index.html, app.js, styles.css, manifest, service-worker)
  backend/      FastAPI + SQLAlchemy + Demucs + Basic Pitch
  docker/       Dockerfile, docker-compose.yml, .env.example
  docs/         DEPLOY.md (hospedagem gratuita)
  tests/        testes sem GPU/modelo
```

## Licença

MIT — use à vontade.
