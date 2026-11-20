# One-command build: `make`. Uses mpicxx if available, else a serial-only build.
MPICXX := $(shell command -v mpicxx 2>/dev/null)
ifeq ($(MPICXX),)
  CXX  := c++
  DEFS :=
else
  CXX  := mpicxx
  DEFS := -DHEAT_USE_MPI
endif

# -ffp-contract=off: no fused multiply-add, so x86/ARM/GPU results are bit-identical
CXXFLAGS := -std=c++17 -O3 -ffp-contract=off -Wall -Wextra $(DEFS)
SRC := src/main.cpp src/params.cpp src/serial.cpp
HDR := src/heat.hpp

heat: $(SRC) $(HDR)
	$(CXX) $(CXXFLAGS) -o $@ $(SRC)

clean:
	rm -f heat

.PHONY: clean
