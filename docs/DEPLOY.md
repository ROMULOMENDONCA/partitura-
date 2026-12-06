# Hospedar grátis para testar — Partitura PWA

Tudo aqui é plano gratuito, sem cartão. O backend com IA é o gargalo: no
gratuito ele dorme quando ninguém usa e a separação demora minutos na CPU.
Teste com músicas de 1–2 minutos primeiro.

## Visão geral

| Parte | Onde (grátis) | O que faz |
|---|---|---|
| Frontend (PWA) | Vercel ou Netlify | Site estático, instalável no celular |
| Backend (FastAPI) | Render (grátis) ou Hugging Face Spaces (CPU grátis) | Upload, separação, partitura, login |
| Banco de dados | Supabase (Postgres grátis) | Usuários, músicas, canais, partituras |

## 1. Banco de dados — Supabase (grátis)

1. Crie uma conta em supabase.com e um projeto novo.
2. Em **Settings → Database**, copie a **Connection string** (URI do Postgres).
3. Guarde a senha que você criou para o banco — ela vai na variável `DATABASE_URL`.
4. Limite do plano gratuito: 500 MB de banco, o suficiente para testar.

## 2. Backend — Render (grátis) — recomendado para começar

1. Suba este projeto para um repositório no GitHub (público ou privado).
2. Em render.com, crie **New → Web Service** e conecte o repositório.
3. Configurações:
   - **Build Command:** `pip install -r backend/requirements.txt`
   - **Start Command:** `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Root Directory:** deixe em branco (o Render roda na raiz do repo).
   - **Environment:** Python 3.12.
4. Variáveis de ambiente (em **Environment**):
   - `SECRET_KEY` — uma frase longa e aleatória (troque a de teste).
   - `DATABASE_URL` — a URI do Supabase, ex.:
     `postgresql://postgres:SUA_SENHA@db.xxxxx.supabase.co:5432/postgres`
5. Clique em **Deploy**. O primeiro deploy demora — o Demucs baixa o modelo
   só na primeira separação, não no deploy.
6. Anote a URL, ex.: `https://partitura-backend.onrender.com`.
   Teste: abra `https://partitura-backend.onrender.com/api/health` — tem que responder `{"status":"ok"}`.

### Limites honestos do Render gratuito

- O serviço **dorme após inatividade** e leva ~1 minuto para acordar no primeiro acesso.
- Sem GPU: a separação de uma música de 2 minutos pode levar vários minutos.
- O disco é efêmero no plano gratuito — os arquivos enviados podem sumir se
  o serviço reiniciar. Para teste está ok; para uso real, use armazenamento
  externo (ex.: Supabase Storage) — trabalho da v2.

## 2b. Alternativa — Hugging Face Spaces (CPU grátis)

Se o Render ficar lento demais, o Hugging Face Spaces (CPU, gratuito) aceita
um `Dockerfile` — este projeto já tem um em `docker/Dockerfile`. Crie um Space
do tipo Docker, suba o código e configure as mesmas variáveis `SECRET_KEY` e
`DATABASE_URL`. O limite de CPU gratuito também é lento para separar, mas o
espaço não dorme do mesmo jeito que o Render.

## 3. Frontend — Vercel ou Netlify (grátis)

### Vercel

1. Em vercel.com, **Add New → Project**, importe o mesmo repositório.
2. **Root Directory:** `frontend`
3. **Framework Preset:** Other (é HTML/CSS/JS puro, sem build).
4. Deploy. Anote a URL, ex.: `https://partitura.vercel.app`.

### Netlify (alternativa)

1. Em netlify.com, **Add new site → Import an existing project**.
2. **Publish directory:** `frontend`
3. **Build command:** deixe vazio.
4. Deploy.

Depois do deploy, abra o site no celular, entre com o login admin e, no campo
**URL da API**, cole a URL do backend (Render/Spaces). A partir daí o site
fala com o backend hospedado.

## 4. Primeiro teste hospedado

1. Abra o site, faça login como admin:
   - E-mail: `admin@partitura.app`
   - Senha: `change-me-on-first-login`
   - ⚠️ **Troque essa senha imediatamente** — crie um usuário admin novo e
     apague/renomeie a semente, ou troque a senha no banco.
2. Envie um WAV/MP3 de **1–2 minutos**, até 50 MB.
3. Aguarde o status ficar `done` (minutos no plano gratuito).
4. Abra a música, toque cada canal, clique em **Ver partitura**.
5. Baixe o MusicXML e abra no MuseScore para conferir.

## Variáveis de ambiente (resumo)

| Variável | Onde | Exemplo |
|---|---|---|
| `SECRET_KEY` | Backend | frase longa aleatória |
| `DATABASE_URL` | Backend | `postgresql://postgres:...@db.xxxxx.supabase.co:5432/postgres` |

## O que NÃO está incluso aqui

- Eu não criei contas na Vercel, Render, Hugging Face ou Supabase — você
  cria as suas (são gratuitas e pedem só e-mail) e segue os passos acima.
- Domínio próprio não configurado — a URL gratuita (`*.vercel.app`,
  `*.onrender.com`) já serve para testar.
