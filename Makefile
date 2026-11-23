# One-command build: `make`. Uses mpicxx if available, else a serial-only build.
MPICXX := $(shell command -v mpicxx 2>/dev/null)
ifeq ($(MPICXX),)
  CXX     := c++
  DEFS    :=
  TARGETS := heat
  SRC_PAR :=
else
  CXX     := mpicxx
  DEFS    := -DHEAT_USE_MPI -DOMPI_SKIP_MPICXX
  TARGETS := heat hello pingpong
  SRC_PAR := src/strips.cpp src/blocks.cpp
endif

# -ffp-contract=off: no fused multiply-add, so x86/ARM/GPU results are bit-identical
CXXFLAGS := -std=c++17 -O3 -ffp-contract=off -Wall -Wextra $(DEFS)
SRC := src/main.cpp src/params.cpp src/serial.cpp $(SRC_PAR)
HDR := src/heat.hpp

all: $(TARGETS)

heat: $(SRC) $(HDR)
	$(CXX) $(CXXFLAGS) -o $@ $(SRC)

hello: src/hello.cpp
	$(CXX) $(CXXFLAGS) -o $@ $<

pingpong: src/pingpong.cpp
	$(CXX) $(CXXFLAGS) -o $@ $<

clean:
	rm -f heat hello pingpong

.PHONY: all clean
