# Deploy REAL — Partitura PWA (passo a passo, ~5 min + esperas)

O projeto está pronto para subir. Nada aqui foi publicado ainda porque
publicar pede a CONTA do Romulo (Vercel/Render/Supabase) — eu não crio
conta em nome dele e não invento URL. Siga os passos abaixo na sua conta.

## O que já está pronto no projeto

- `render.yaml` — Blueprint do Render: sobe o backend em 1 clique.
- `frontend/vercel.json` — config do frontend estático na Vercel.
- `docker/Dockerfile` + `docker-compose.yml` — backend em container.
- `docker/entrypoint.sh` — agora respeita a variável `$PORT` do Render.
- `backend/requirements.txt` — corrigido em 2026-12-06: inclui
  `torchcodec` e `soundfile` (sem eles a separação falha ao salvar) e
  avisa sobre o problema do basic-pitch no Python 3.12.
- Teste real feito: Demucs htdemucs separou 24 s de música em 55 s de CPU
  — ver `test-real/TEST-REAL.md`. Os 4 canais são reais, não filtros.

## Passo 1 — GitHub (2 min)

1. Crie um repositório no GitHub (pode ser privado) chamado `partitura-pwa`.
2. Suba esta pasta inteira (`partitura_pwa/`) para ele:
   `git init && git add . && git commit -m "Partitura v1" && git push`.
   Não suba `.env` (não existe um real aqui) nem as pastas `.venv-test/`
   e `.venv-check/` (já estão no `.gitignore`).

## Passo 2 — Banco de dados no Supabase (2 min, grátis)

1. Em supabase.com, crie um projeto novo.
2. Em **Settings → Database**, copie a **Connection string** (URI).
3. Ela vai ser a `DATABASE_URL` do passo 3. Formato:
   `postgresql://postgres:SUA_SENHA@db.xxxxx.supabase.co:5432/postgres`

## Passo 3 — Backend no Render (1 clique + espera)

1. Em render.com, **New → Blueprint**, conecte o repositório do passo 1.
2. O `render.yaml` já define tudo: plano gratuito, build
   `pip install -r backend/requirements.txt`, start com uvicorn e
   `healthCheckPath: /api/health`.
3. Em **Environment**, preencha:
   - `SECRET_KEY` — já vem gerada pelo Blueprint; pode trocar por uma
     frase longa sua.
   - `DATABASE_URL` — cole a URI do Supabase (passo 2). Sem ela, o
     backend usa SQLite local e perde os dados se reiniciar.
4. Clique em **Deploy** e aguarde (o primeiro deploy baixa torch+demucs,
   demora vários minutos — é normal).
5. Anote a URL, ex.: `https://partitura-backend.onrender.com`.
   Teste: abra `https://partitura-backend.onrender.com/api/health` —
   tem que responder `{"status":"ok"}`.
6. **Primeira separação:** o modelo Demucs (80 MB) baixa só na primeira
   música. Envie uma música de 1–2 min e aguarde alguns minutos.

Limites do gratuito (honestos): o serviço dorme após inatividade e leva
~1 min para acordar; o disco é efêmero — arquivos enviados podem sumir
se o serviço reiniciar (para uso real, Supabase Storage — trabalho da v2).

## Passo 4 — Frontend na Vercel (1 min, grátis)

1. Em vercel.com, **Add New → Project**, importe o mesmo repositório.
2. **Root Directory:** `frontend`. **Framework Preset:** Other.
3. Deploy. Anote a URL, ex.: `https://partitura.vercel.app`.

## Passo 5 — Ligar os dois e testar

1. Abra o site da Vercel no celular.
2. Faça login como admin — e-mail `admin@partitura.app`, senha
   `change-me-on-first-login` — **troque essa senha imediatamente**.
3. No campo **URL da API**, cole a URL do backend do Render (passo 3).
4. Envie um WAV/MP3 de 1–2 min, aguarde o status ficar `done`, toque
   cada canal e clique em **Ver partitura**.

## Alternativa — Hugging Face Spaces (se o Render ficar lento)

Crie um Space do tipo Docker, suba o código com o `docker/Dockerfile` e
configure as mesmas variáveis `SECRET_KEY` e `DATABASE_URL`. A CPU
gratuita também é lenta para separar, mas o Space não dorme como o Render.

## O que NÃO fazer

- Não use a senha de admin `change-me-on-first-login` em produção.
- Não envie músicas longas no primeiro teste — comece com 1–2 min.
- Não espere separação instantânea no gratuito: 2 min de música levam
  vários minutos de CPU.
