# HemoConnect Backend

## Estrutura inicial

```text
back-end/
  app/
    __init__.py
    main.py
    api/
      __init__.py
      routes/
        __init__.py
        auth.py
        users.py
        donors.py
        appointments.py
    core/
      config.py
    db/
      database.py
    models/
      user.py
    schemas/
      user.py
  .env
  requirements.txt
```

## Como rodar

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
.venv\Scripts\activate      # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Observações

- A estrutura foi montada para crescer com FastAPI
- As rotas ficam separadas por módulo
- Os modelos e schemas já estão organizados
- A API está pronta para receber mais módulos como `hospitals`, `blood_banks`, `notifications` e outros
