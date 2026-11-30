PORT ?= 8000
HOST ?= 127.0.0.1
HOJA_PORT ?= 8001
PYTHON ?= python3

.PHONY: start stop preview-hoja help

help:
	@echo "make start            Serve the presentation at http://localhost:$(PORT)/"
	@echo "make start PORT=3000  Use a different port"
	@echo "make stop             Stop the running presentation server"
	@echo "make preview-hoja     Preview the parish sheet at http://localhost:$(HOJA_PORT)/plantilla.html"

start:
	@command -v node >/dev/null || { echo "Node.js is required"; exit 1; }
	@HOST=$(HOST) PORT=$(PORT) node scripts/serve.js

preview-hoja:
	@$(PYTHON) hoja-parroquial/vista_previa.py --host $(HOST) --port $(HOJA_PORT)

stop:
	@found=0; \
	for p in /proc/[0-9]*; do \
		if [ "$$(cat $$p/cmdline 2>/dev/null | tr '\0' ' ')" = "node scripts/serve.js " ]; then \
			found=1; \
			if kill $${p#/proc/} 2>/dev/null; then echo "Stopped server (pid $${p#/proc/})"; \
			else echo "Cannot stop pid $${p#/proc/} (owned by another user, try: sudo make stop)"; fi; \
		fi; \
	done; \
	[ $$found -eq 1 ] || echo "No presentation server running"
