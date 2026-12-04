# Builds one shared library per vendored header. No network needed.
CXX ?= g++
CXXFLAGS ?= -O2 -std=c++17 -fPIC -fvisibility=hidden
LIBDIR := fbs_gyro/_lib

# Optional FBS speed kernels: every fbs_gyro/fast/csrc/<name>.cpp -> $(LIBDIR)/lib<name>.so
FAST_SRC := $(wildcard fbs_gyro/fast/csrc/*.cpp)
FAST_LIBS := $(patsubst fbs_gyro/fast/csrc/%.cpp,$(LIBDIR)/lib%.so,$(FAST_SRC))

all: $(LIBDIR)/libgyrorank.so $(LIBDIR)/libprymgyrosort.so $(FAST_LIBS)

$(LIBDIR)/lib%.so: shim/shim_%.cpp vendor/%/gyro_rank.hpp
	@mkdir -p $(LIBDIR)
	$(CXX) $(CXXFLAGS) -shared -Wl,--exclude-libs,ALL $< -o $@ \
	  -Wl,--version-script=shim/exports.map

$(LIBDIR)/lib%.so: fbs_gyro/fast/csrc/%.cpp $(wildcard fbs_gyro/fast/csrc/*.hpp)
	@mkdir -p $(LIBDIR)
	$(CXX) -O3 -std=c++17 -fPIC -fvisibility=hidden -shared $< -o $@

test: all
	python3 -m pytest -q tests

clean:
	rm -rf $(LIBDIR)

.PHONY: all test clean
