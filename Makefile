# make demo to look at it, make run for your own numbers, make test before a merge. Nothing here downloads anything, and only make install writes outside of this folder.
WORK ?=
BIN ?= $(HOME)/.local/bin
LOOK := $(CURDIR)/tmp/look
# python3 may be a script that looks up its version at each start, as with pyenv. So the real one is looked up once and stands first for all that a check starts.
REAL = PATH="$$(dirname "$$(python3 -c 'import sys; print(sys.executable)')"):$$PATH"; export PATH;

.PHONY: help setup install uninstall run demo test speed test-all read slower lint look film clean
help:
	@echo "make setup            say what is there and what is missing"
	@echo "make demo             the screen with made-up numbers, all keys work"
	@echo "make run WORK=~/code  the screen with your own, from the folder that has your repositories"
	@echo "make install          the program phactory-metrics into ~/.local/bin, so that the Phactory Floor finds it. BIN=... for another folder"
	@echo "make uninstall        takes it away again"
	@echo "make test             all checks, about a minute"
	@echo "make speed            from a key or a move of the pointer to the first change, at most 100 ms"
	@echo "make test-all         the same, and the pictures too, up to JOBS=4 side by side. For a merge"
	@echo "make slower OLD=origin/main NEW=HEAD    whether a commit answers slower, in half an hour. For GitHub's Macs"
	@echo "make lint             ruff for Python and shellcheck for the shell scripts, and no fault is let through"
	@echo "make look             pictures of the screen in seven sizes, into tmp/look"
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
	@$(REAL) checks/now.py && checks/against_git.py && checks/cost.py && checks/report.py && checks/strip.py && checks/signs.py && checks/keys.py

speed:
	@$(REAL) checks/speed.py

read:
	@sh -n now && sh -n checks/setup.sh && sh -n checks/install.sh && python3 -c "import ast, glob; [ast.parse(open(f).read(), f) for f in glob.glob('*.py') + glob.glob('*/*.py')]" && echo "all files can be read"

# For GitHub's Macs, since it takes half an hour and no test gets a Mac of ours for itself. GONE="a step;another" names what was taken away on purpose.
slower:
	@$(REAL) SLOWER_GONE="$(GONE)" checks/slower.py $(OLD) $(NEW) checks/speed.py

# F and E9 of ruff are mistakes, such as a name that isn't there or is never used. Its rules of style are not asked for.
lint: read
	@$(REAL) for tool in ruff shellcheck; do command -v $$tool >/dev/null || { echo "$$tool is not on this Mac, so make lint can say nothing" >&2; exit 1; }; done; \
	ruff check --quiet --no-cache --select F,E9 . && shellcheck --severity=warning now checks/*.sh && echo "ruff and shellcheck find nothing"

# Everything that the project has. Each file in checks/ is a part here or stands in OTHERS with its reason, and one that is in neither makes it fail.
#   setup.sh    is the part setup: what is missing on this Mac fails there by its name
#   now.test    is played by the part look. Whether the pictures are right only an eye can say
#   install.sh  is make install and no check
#   clean.py    needs data/ of the Mac that works on it, and finds common words too if a folder has such a name. So a person reads it before a commit
#   speed.py    judges time, which a busy machine makes longer. So slower.py plays it with 2 commits in turns: make slower OLD=origin/main NEW=HEAD
# make film isn't in it either, since it writes docs/film.webp anew.
JOBS := 4
SIDE := setup files lint look now against_git cost report strip signs slower keys
OTHERS := setup.sh now.test install.sh clean.py speed.py
RESULTS := $(CURDIR)/tmp/test-all
RUN_setup = out=$$(checks/setup.sh); code=$$?; echo "$$out"; [ $$code = 0 ] && ! echo "$$out" | grep -q "^missing"
RUN_files = for f in $$(ls checks | grep -v __pycache__); do case " $(OTHERS) $(SIDE:%=%.py) " in *" $$f "*) ;; *) echo "WRONG checks/$$f is no part of make test-all and has no reason"; exit 1;; esac; done; echo "each file in checks/ has its place"
RUN_lint = $(MAKE) lint
# Its rule, with made-up times. What it prints has lines that begin with WRONG on purpose, and those would be counted.
RUN_slower = said=$$(checks/slower.py test) && echo "ok    the rule of slower.py" || { echo "$$said"; exit 1; }
RUN_look = out=$$($(MAKE) look 2>&1) && echo "$$out" && ! echo "$$out" | grep -qi "^wrong"

test-all:
	@$(REAL) rm -rf "$(RESULTS)" && mkdir -p "$(RESULTS)" && docs/demo.py; \
	$(MAKE) -s -j $(JOBS) $(SIDE:%=part-%); \
	good=0 bad=0 none=0 worst=0; \
	for p in $(SIDE); do code=$$(cat "$(RESULTS)/$$p.code" 2>/dev/null); \
	  case $$code in 0) good=$$((good + 1));; "") none=$$((none + 1)); echo "$$p did not run";; *) bad=$$((bad + 1)); [ $$code -gt $$worst ] && worst=$$code;; esac; done; \
	[ $$none = 0 ] || [ $$worst != 0 ] || worst=1; \
	echo "test-all: $$good parts passed, $$bad failed, $$none did not run. $$(cat "$(RESULTS)"/*.log | grep -c "^ok ") checks are ok, $$(cat "$(RESULTS)"/*.log | grep -c "^WRONG ") wrong. The speed isn't in it: make slower"; exit $$worst

# One part, which is the file of its name in checks/ if nothing else is said above. What it says goes into a file, and all of it is shown if it fails. One that says nothing has checked nothing, so it fails too.
part-%:
	@( $(or $(RUN_$*),checks/$*.py) ) > "$(RESULTS)/$*.log" 2>&1; code=$$?; [ $$code != 0 ] || grep -q . "$(RESULTS)/$*.log" || { echo "it said nothing" > "$(RESULTS)/$*.log"; code=1; }; [ $$code = 0 ] && echo "passed  $*" || { echo "FAILED  $*, with $$code:"; cat "$(RESULTS)/$*.log"; }; echo $$code > "$(RESULTS)/$*.code"

look:
	@$(REAL) mkdir -p $(LOOK) && sed 's#shot #shot $(LOOK)/#' checks/now.test > $(LOOK)/now.test && ./now demo test ground < $(LOOK)/now.test

film:
	@docs/film.py

clean:
	@rm -rf tmp/demo tmp/look tmp/film tmp/check tmp/report tmp/keys tmp/test-all tmp/slower
