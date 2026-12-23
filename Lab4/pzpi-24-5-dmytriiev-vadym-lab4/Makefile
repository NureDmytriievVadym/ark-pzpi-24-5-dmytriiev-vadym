CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -I firmware/calure_timer
BUILD_DIR ?= build
PIO ?= pio
WOKWI_ENV ?= wokwi

CORE_SOURCES = firmware/calure_timer/calure_core.cpp firmware/calure_timer/json.cpp
SIMULATOR_SOURCES = simulator/main.cpp simulator/host_transport.cpp $(CORE_SOURCES)
TEST_SOURCES = tests/test_core.cpp $(CORE_SOURCES)

.PHONY: all simulator test wokwi clean

all: simulator test

simulator: $(BUILD_DIR)/calure_iot_sim

$(BUILD_DIR)/calure_iot_sim: $(SIMULATOR_SOURCES)
	@mkdir -p $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $(SIMULATOR_SOURCES) -o $@

test: $(BUILD_DIR)/test_core
	$(BUILD_DIR)/test_core

$(BUILD_DIR)/test_core: $(TEST_SOURCES)
	@mkdir -p $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $(TEST_SOURCES) -o $@

wokwi:
	$(PIO) run -d firmware -e $(WOKWI_ENV)

clean:
	rm -rf $(BUILD_DIR) firmware/.pio
