.PHONY: install install-backend install-frontend dev dev-backend dev-frontend build

install: install-backend install-frontend

install-backend:
	cd backend && python3 -m venv venv && venv/bin/pip install -r requirements.txt

install-frontend:
	cd frontend && npm install

dev-backend:
	cd backend && venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 18001 --workers 1

dev-frontend:
	cd frontend && npm run dev

# 两个进程同时启动（需要支持 & 的 shell）
dev:
	@echo "启动后端 (18001) 和前端 (13001)..."
	@make dev-backend &
	@make dev-frontend

build:
	cd frontend && npm run build

start:
	@echo "启动后端 (18001)..."
	@cd backend && venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 18001 --workers 1 &
	@echo "启动前端 (13001)..."
	@cd frontend && npm run start
