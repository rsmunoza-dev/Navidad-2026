PORT ?= 8000
HOST ?= 127.0.0.1

.PHONY: start stop help

help:
	@echo "make start            Serve the presentation at http://localhost:$(PORT)/"
	@echo "make start PORT=3000  Use a different port"
	@echo "make stop             Stop the running presentation server"

start:
	@command -v node >/dev/null || { echo "Node.js is required"; exit 1; }
	@HOST=$(HOST) PORT=$(PORT) node scripts/serve.js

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
