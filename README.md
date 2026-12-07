# HemoConnect Backend

## Como rodar

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
.venv\Scripts\activate      # Windows
pip install -r requirements.txt
uvicorn app.main:app --host ip_da_maquina --port 8000 --reload    

192.168.15.9
```
