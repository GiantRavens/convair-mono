# Convair Mono — build the four faces, self-test them, refresh the specimen.
#
#   make            build + verify + specimen
#   make fonts      just the four TTFs
#   make verify     self-test whatever is in fonts/
#   make specimen   regenerate specimen.html (also writes the woff2)
#   make clean      remove built artefacts
#
# Needs FontForge for the build and fonttools for the self-test:
#   brew install fontforge woff2 && uv pip install fonttools brotli

FF      ?= fontforge
PY      ?= python3
SRC     ?= $(HOME)/src/routed-gothic/src/basefont/routed-gothic-stroke-source.sfd
OUT      = fonts
STYLES   = Regular Italic Bold BoldItalic
TTFS     = $(addprefix $(OUT)/ConvairMono-,$(addsuffix .ttf,$(STYLES)))

.PHONY: all fonts verify specimen clean
all: fonts verify specimen

fonts: $(TTFS)

# Regular and Italic are cut at weight 68; Bold and Bold Italic at 96, the
# weight upstream designed at. See README "Weight -- why 96 became the Bold".
$(OUT)/ConvairMono-Regular.ttf: build.py
	$(FF) -script build.py --source "$(SRC)"
$(OUT)/ConvairMono-Italic.ttf: build.py
	$(FF) -script build.py --source "$(SRC)" --slant 22.5
$(OUT)/ConvairMono-Bold.ttf: build.py
	$(FF) -script build.py --source "$(SRC)" --weight 96 --bold
$(OUT)/ConvairMono-BoldItalic.ttf: build.py
	$(FF) -script build.py --source "$(SRC)" --weight 96 --bold --slant 22.5

verify:
	@for s in $(STYLES); do \
	  printf '%-12s ' "$$s"; \
	  $(PY) verify.py $(OUT)/ConvairMono-$$s.ttf | tail -1; \
	done

specimen:
	$(PY) make-specimen.py

clean:
	rm -f $(OUT)/ConvairMono-*.ttf $(OUT)/ConvairMono-*.woff2 specimen.html
