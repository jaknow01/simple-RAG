# 🚀 Quick Start - RAG Experimentation Platform

## ✅ System jest gotowy!

Wszystkie serwisy są skonfigurowane i działają poprawnie:
- ✅ Backend API (FastAPI + LlamaIndex) - port 8080
- ✅ Parser Service (DeepDoc) - port 8000
- ✅ PostgreSQL - port 5432
- ✅ Qdrant (Vector Store) - port 6333
- ⚠️ Frontend - uruchamiany lokalnie (port 3000)

## Najszybsza metoda uruchomienia

### 1. Uruchom backend i infrastrukturę (już działa!)
```bash
cd /home/mim/simple-RAG

# Wszystkie kontenery są już uruchomione
docker compose ps

# Jeśli trzeba uruchomić od nowa:
docker compose up -d
```

### 2. Uruchom frontend
```bash
cd apps/web
npm install
npm run dev
```

### 3. Otwórz aplikację
- **Frontend:** http://localhost:3000
- **Backend API (Swagger):** http://localhost:8080/docs
- **Qdrant Dashboard:** http://localhost:6333/dashboard
- **Parser Service:** http://localhost:8000/docs

## Struktura systemu

```
┌─────────────┐
│  Frontend   │ :3000
│ React+Vite  │
└──────┬──────┘
       │ HTTP
┌──────▼──────┐
│ Backend API │ :8080
│   FastAPI   │
└─┬─────┬─────┘
  │     │
  │     └──────────┐
  │                │
┌─▼────────┐  ┌───▼─────┐  ┌──────────┐
│PostgreSQL│  │ Parser  │  │  Qdrant  │
│  :5432   │  │ :8000   │  │ :6333    │
└──────────┘  └─────────┘  └──────────┘
```

## Serwisy

| Serwis | Port | Opis |
|--------|------|------|
| **backend** | 8080 | FastAPI + LlamaIndex - główne API |
| **parser** | 8000 | DeepDoc - parsing PDF |
| **postgres** | 5432 | Baza danych |
| **qdrant** | 6333 | Vector store |
| **frontend** | 3000 | React UI |

## Health checks

```bash
# Sprawdź czy wszystko działa
curl http://localhost:8080/api/v1/health
curl http://localhost:8000/health
curl http://localhost:6333/readyz
```

## Rozwiązywanie problemów

### Frontend pokazuje "ECONNREFUSED 127.0.0.1:8080"
➡️ Backend nie działa. Sprawdź:
```bash
docker compose ps backend
docker compose logs backend
docker compose up -d backend --build
```

### Backend nie może połączyć się z bazą
➡️ PostgreSQL nie jest gotowy:
```bash
docker compose logs postgres
docker compose restart postgres
```

### Parser zwraca błędy przy budowaniu
➡️ Zależności systemowe. Sprawdź Dockerfile i przebuduj:
```bash
docker compose build parser --no-cache
```

## Zatrzymanie systemu

```bash
# Zatrzymaj wszystko
docker compose down

# Zatrzymaj i usuń dane
docker compose down -v
```

## Więcej informacji

Zobacz [INSTALLATION.md](INSTALLATION.md) dla pełnej dokumentacji i lokalnego uruchamiania.
