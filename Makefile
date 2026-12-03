# Builds one shared library per vendored header. No network needed.
CXX ?= g++
CXXFLAGS ?= -O2 -std=c++17 -fPIC -fvisibility=hidden
LIBDIR := fbs_gyro/_lib

all: $(LIBDIR)/libgyrorank.so $(LIBDIR)/libprymgyrosort.so

$(LIBDIR)/lib%.so: shim/shim_%.cpp vendor/%/gyro_rank.hpp
	@mkdir -p $(LIBDIR)
	$(CXX) $(CXXFLAGS) -shared -Wl,--exclude-libs,ALL $< -o $@ \
	  -Wl,--version-script=shim/exports.map

test: all
	python3 -m pytest -q tests

clean:
	rm -rf $(LIBDIR)

.PHONY: all test clean
