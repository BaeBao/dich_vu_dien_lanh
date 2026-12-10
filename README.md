# Module 3 - Tiep nhan yeu cau va phan cong ky thuat

Module nay gom:
- FastAPI backend va REST API
- MySQL schemas bang SQLAlchemy
- Ung dung desktop PySide6
- Quy trinh yeu cau, lich hen, phan cong va lich su

## 1. Cai dat

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

Mac dinh `.env.example` dung SQLite de co the chay ngay. Khi da co MySQL,
doi `DATABASE_URL` trong `.env` sang chuoi ket noi MySQL va tao bang bang:

```powershell
mysql -u root -p < sql/schema.sql
```

Cap nhat `DATABASE_URL`, `AUTH_API_KEY`, `JWT_SECRET` trong `.env`.

## 2. Chay server

```powershell
python -m app.main
```

API docs: `http://127.0.0.1:8000/docs`

## 3. Chay ung dung PySide6

```powershell
python -m client.main
```

API client doc `X-API-Key` tu `CLIENT_API_KEY` hoac GUI dang nhap.

## Xac thuc

Tai khoan demo se tu dong duoc tao khi server khoi dong:

| Tai khoan | Mat khau | Vai tro |
|---|---|---|
| admin | Admin123! | Quan tri vien |
| truongkt | Truong123! | Truong ky thuat |
| kythuat1 | Kythuat123! | Ky thuat vien |

API ho tro hai cach:
- `X-API-Key: <AUTH_API_KEY>` cho tich hop module nay
- `Authorization: Bearer <JWT>` voi JWT co claim `role` va secret chung

Dat `AUTH_DISABLED=true` chi trong moi truong development de bo qua xac thuc.

## API chinh

- `GET/POST /api/v1/requests`
- `GET/PATCH/DELETE /api/v1/requests/{id}`
- `POST /api/v1/requests/{id}/confirm`
- `POST /api/v1/requests/{id}/cancel`
- `GET/POST /api/v1/appointments`
- `PATCH /api/v1/appointments/{id}`
- `GET/POST /api/v1/technicians`
- `GET/POST /api/v1/assignments`
- `POST /api/v1/assignments/{id}/accept`
- `POST /api/v1/assignments/{id}/reassign`
- `GET /api/v1/assignments/history/{request_id}`
- `GET /api/v1/dashboard/summary`

Tat ca cac response loi dung dinh dang:

```json
{"detail":"Noi dung loi"}
```
