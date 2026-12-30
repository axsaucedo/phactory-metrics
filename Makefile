# make demo to look at it, make run for your own numbers, make test before a merge. Nothing here downloads anything, and only make install writes outside of this folder.
WORK ?=
BIN ?= $(HOME)/.local/bin
LOOK := $(CURDIR)/tmp/look
# python3 may be a script that looks up its version at each start, as with pyenv. So the real one is looked up once and stands first for all that a check starts.
REAL = PATH="$$(dirname "$$(python3 -c 'import sys; print(sys.executable)')"):$$PATH"; export PATH;

.PHONY: help setup install uninstall run demo test speed read lint look film clean
help:
	@echo "make setup            say what is there and what is missing"
	@echo "make demo             the screen with made-up numbers, all keys work"
	@echo "make run WORK=~/code  the screen with your own, from the folder that has your repositories"
	@echo "make install          the program phactory-metrics into ~/.local/bin, so that the Phactory Floor finds it. BIN=... for another folder"
	@echo "make uninstall        takes it away again"
	@echo "make test             all checks"
	@echo "make speed            from a key or a move of the pointer to the first change, at most 100 ms"
	@echo "make lint             ruff for Python and shellcheck for the shell scripts, and no fault is let through"
	@echo "make look             pictures of the screen in six sizes, into tmp/look"
	@echo "make film             docs/film.webp anew. It needs Pillow"
	@echo "make clean            what the demo, the checks and the pictures left in tmp"

setup:
	@checks/setup.sh

install:
	@checks/install.sh "$(BIN)"

uninstall:
	@checks/install.sh "$(BIN)" remove

demo:
	@./now demo

run:
	@$(if $(WORK),METRICS_WORK="$(WORK)") ./now

test: read
	@$(REAL) checks/now.py && checks/github.py && checks/report.py && checks/strip.py && checks/keys.py

speed:
	@$(REAL) checks/speed.py

read:
	@sh -n now && sh -n checks/setup.sh && sh -n checks/install.sh && python3 -c "import ast, glob; [ast.parse(open(f).read(), f) for f in glob.glob('*.py') + glob.glob('*/*.py')]" && echo "all files can be read"

# F and E9 of ruff are mistakes, such as a name that isn't there or is never used. Its rules of style are not asked for.
lint: read
	@$(REAL) for tool in ruff shellcheck; do command -v $$tool >/dev/null || { echo "$$tool is not on this Mac, so make lint can say nothing" >&2; exit 1; }; done; \
	ruff check --quiet --no-cache --select F,E9 . && shellcheck --severity=warning now checks/*.sh && echo "ruff and shellcheck find nothing"

look:
	@$(REAL) mkdir -p $(LOOK) && sed 's#shot #shot $(LOOK)/#' checks/now.test | ./now demo test ground

film:
	@docs/film.py

clean:
	@rm -rf tmp/demo tmp/look tmp/film tmp/check tmp/hub tmp/report tmp/keys
