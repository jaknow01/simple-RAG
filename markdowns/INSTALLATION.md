# Instrukcja uruchamiania RAG Experimentation Platform

## Przegląd architektury

System składa się z następujących komponentów:

1. **Backend API** (FastAPI + LlamaIndex) - port 8080
2. **Parser Service** (DeepDoc/RAGFlow) - port 8000  
3. **PostgreSQL** - port 5432
4. **Qdrant** (Vector Store) - porty 6333/6334
5. **Frontend** (React + Vite) - port 3000

## Metoda 1: Uruchomienie przez Docker Compose (ZALECANE)

### Wymagania:
- Docker i Docker Compose zainstalowane
- Port 3000, 8080, 8000, 5432, 6333, 6334 wolne

### Kroki:

1. **Upewnij się że plik .env jest prawidłowo skonfigurowany:**
   ```bash
   cat .env
   # Powinien zawierać:
   # POSTGRES_HOST=postgres
   # QDRANT_HOST=qdrant
   # PARSER_HOST=parser
   # OPENAI_API_KEY=sk-...
   ```

2. **Uruchom wszystkie serwisy:**
   ```bash
   docker compose up -d --build
   ```

3. **Sprawdź status kontenerów:**
   ```bash
   docker compose ps
   # Wszystkie powinny być "Up (healthy)"
   ```

4. **Sprawdź logi w razie problemów:**
   ```bash
   # Backend API
   docker compose logs -f backend
   
   # Parser
   docker compose logs -f parser
   
   # Baza danych
   docker compose logs -f postgres
   
   # Vector store
   docker compose logs -f qdrant
   ```

5. **Uruchom frontend:**
   ```bash
   cd apps/web
   npm install
   npm run dev
   ```

6. **Otwórz aplikację:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8080/docs (Swagger UI)
   - Parser Service: http://localhost:8000/docs
   - Qdrant Dashboard: http://localhost:6333/dashboard

### Zatrzymanie systemu:
```bash
docker compose down

# Aby usunąć też dane (volumes):
docker compose down -v
```

## Metoda 2: Uruchomienie lokalne (Development)

### Wymagania:
- Python 3.13+
- Node.js 18+
- `uv` (package manager)
- Docker (tylko dla infrastruktury: postgres, qdrant, parser)

### Kroki:

1. **Uruchom tylko infrastrukturę w Docker:**
   ```bash
   docker compose up -d postgres qdrant parser
   ```

2. **Zmień plik .env na lokalne ustawienia:**
   ```bash
   cp .env.local .env
   # Lub ręcznie zmień:
   # POSTGRES_HOST=localhost
   # QDRANT_HOST=localhost
   # PARSER_HOST=localhost
   ```

3. **Zainstaluj zależności Python:**
   ```bash
   uv sync
   ```

4. **Uruchom migracje bazy danych:**
   ```bash
   cd apps/api
   uv run alembic upgrade head
   cd ../..
   ```

5. **Uruchom backend:**
   ```bash
   uv run uvicorn apps.api.app.main:app --reload --port 8080
   ```

6. **W drugim terminalu uruchom frontend:**
   ```bash
   cd apps/web
   npm install
   npm run dev
   ```

7. **Otwórz aplikację:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8080/docs

## Rozwiązywanie problemów

### Backend nie może połączyć się z bazą danych

**Objaw:**
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Rozwiązanie:**
```bash
# Sprawdź czy postgres działa
docker compose ps postgres

# Sprawdź logi
docker compose logs postgres

# Zrestartuj
docker compose restart postgres
```

### Frontend pokazuje błędy proxy (ECONNREFUSED 127.0.0.1:8080)

**Objaw:**
```
[vite] http proxy error: /api/v1/...
Error: connect ECONNREFUSED 127.0.0.1:8080
```

**Rozwiązanie:**
```bash
# Backend nie działa! Sprawdź:
docker compose ps backend
docker compose logs backend

# Jeśli kontener nie istnieje:
docker compose up -d backend --build
```

### Parser Service nie startuje

**Objaw:**
```
ERROR: Package 'libgl1-mesa-glx' has no installation candidate
```

**Rozwiązanie:**
Już naprawione w Dockerfile - użyj `libgl1` zamiast `libgl1-mesa-glx`

### Migracje bazy danych nie działają

**Objaw:**
```
alembic.util.exc.CommandError: Can't locate revision identified by '...'
```

**Rozwiązanie:**
```bash
# Wejdź do kontenera
docker compose exec backend bash

# Sprawdź status migracji
cd /app/apps/api
alembic current
alembic history

# Uruchom migracje
alembic upgrade head
```

### Brak modułu lub import error

**Objaw:**
```
ModuleNotFoundError: No module named 'llama_index'
```

**Rozwiązanie:**
```bash
# Przebuduj obraz
docker compose build backend --no-cache

# Lub lokalnie:
uv sync --reinstall
```

## Sprawdzanie czy system działa

### Health Checks:

```bash
# Backend API
curl http://localhost:8080/api/v1/health

# Parser Service  
curl http://localhost:8000/health

# Qdrant
curl http://localhost:6333/readyz

# PostgreSQL
docker compose exec postgres pg_isready -U raguser
```

Wszystkie powinny zwrócić pozytywną odpowiedź.

## Pierwsze kroki po uruchomieniu

1. **Otwórz frontend:** http://localhost:3000
2. **Przejdź do Datasets** i dodaj nowy dataset
3. **Upload dokumentów** (PDF, CSV, JSON)
4. **Utwórz Config** z parametrami RAG (embedding, chunking)
5. **Zbuduj Index** z datasetu + config
6. **Testuj query** w sekcji Queries
7. **Uruchom evaluation** z pliku `data/rag_dataset.json`

## Użyteczne komendy Docker Compose

```bash
# Status wszystkich serwisów
docker compose ps

# Logi z wszystkich serwisów
docker compose logs -f

# Restart konkretnego serwisu
docker compose restart backend

# Przebudowanie obrazu
docker compose build backend --no-cache

# Usunięcie i ponowne utworzenie
docker compose up -d --force-recreate backend

# Wejście do kontenera
docker compose exec backend bash

# Czyszczenie systemu
docker compose down -v
docker system prune -a
```

## Zmienne środowiskowe

### Wymagane:
- `OPENAI_API_KEY` - dla embeddings i LLM

### Opcjonalne:
- `ANTHROPIC_API_KEY` - dla Claude
- `COHERE_API_KEY` - dla reranker
- `HF_TOKEN` - dla HuggingFace models
- `DEBUG=true` - włącza szczegółowe logi
- `DEVICE=cuda` - dla GPU (wymaga nvidia-docker)

## Struktura portów

| Serwis  | Port | Opis |
|---------|------|------|
| Frontend | 3000 | React app |
| Backend | 8080 | FastAPI + LlamaIndex |
| Parser | 8000 | DeepDoc service |
| PostgreSQL | 5432 | Database |
| Qdrant HTTP | 6333 | Vector store API |
| Qdrant gRPC | 6334 | Vector store gRPC |

## Persistence

Dane są przechowywane w Docker volumes:
- `postgres_data` - baza danych
- `qdrant_data` - vector embeddings
- `parser_temp` - cache parsera
- `parser_models` - modele ML
- `./data` - uploaded dokumenty (mounted z hosta)

Aby usunąć wszystkie dane:
```bash
docker compose down -v
rm -rf data/uploads/*
```
