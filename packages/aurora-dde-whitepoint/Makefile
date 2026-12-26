# SPDX-License-Identifier: GPL-2.0-or-later

NAME    = aurora-dde-whitepoint
VERSION = 0.1.0

PREFIX        ?= /usr
BINDIR        ?= $(PREFIX)/bin
USERUNITDIR   ?= $(PREFIX)/lib/systemd/user
USERPRESETDIR ?= $(PREFIX)/lib/systemd/user-preset
DESTDIR       ?=

CXX       ?= g++
CC        ?= gcc
PKGCONFIG ?= pkg-config
WAYLAND_SCANNER ?= $(shell $(PKGCONFIG) --variable=wayland_scanner wayland-scanner)

CXXFLAGS ?= -O2 -g
CFLAGS   ?= -O2 -g
WARNINGS  = -Wall -Wextra

CLIENT_CFLAGS := $(shell $(PKGCONFIG) --cflags wayland-client libsystemd)
CLIENT_LIBS   := $(shell $(PKGCONFIG) --libs wayland-client libsystemd)
SERVER_CFLAGS  = $(shell $(PKGCONFIG) --cflags wayland-server)
SERVER_LIBS    = $(shell $(PKGCONFIG) --libs wayland-server)

PROTOCOL = treeland-output-white-point-unstable-v1
B        = build

DIST_FILES = Makefile README.md LICENSE LICENSE.MIT $(NAME).spec src protocol data tests

all: $(B)/$(NAME) $(B)/$(NAME).service

$(B):
	mkdir -p $(B)

$(B)/$(PROTOCOL)-client-protocol.h: protocol/$(PROTOCOL).xml | $(B)
	$(WAYLAND_SCANNER) client-header $< $@

$(B)/$(PROTOCOL)-server-protocol.h: protocol/$(PROTOCOL).xml | $(B)
	$(WAYLAND_SCANNER) server-header $< $@

$(B)/$(PROTOCOL)-protocol.c: protocol/$(PROTOCOL).xml | $(B)
	$(WAYLAND_SCANNER) private-code $< $@

$(B)/protocol.o: $(B)/$(PROTOCOL)-protocol.c
	$(CC) $(CPPFLAGS) $(CFLAGS) $(CLIENT_CFLAGS) -c $< -o $@

$(B)/ambientwhitepoint.o: src/ambientwhitepoint.cpp src/ambientwhitepoint.h | $(B)
	$(CXX) -std=c++20 $(CPPFLAGS) $(CXXFLAGS) $(WARNINGS) -c $< -o $@

$(B)/main.o: src/main.cpp src/ambientwhitepoint.h src/whitepointmap.h $(B)/$(PROTOCOL)-client-protocol.h
	$(CXX) -std=c++20 $(CPPFLAGS) $(CXXFLAGS) $(WARNINGS) -I$(B) $(CLIENT_CFLAGS) -c $< -o $@

$(B)/$(NAME): $(B)/main.o $(B)/ambientwhitepoint.o $(B)/protocol.o
	$(CXX) $(CXXFLAGS) $(LDFLAGS) $^ $(CLIENT_LIBS) -o $@

$(B)/$(NAME).service: data/$(NAME).service.in | $(B)
	sed 's|@bindir@|$(BINDIR)|' $< > $@

# The policy against Aurora's test vectors. Needs nothing but a compiler.
$(B)/test_policy: tests/test_policy.cpp tests/ambient-test-vectors.h src/whitepointmap.h $(B)/ambientwhitepoint.o
	$(CXX) -std=c++20 $(CPPFLAGS) $(CXXFLAGS) $(WARNINGS) $(LDFLAGS) tests/test_policy.cpp $(B)/ambientwhitepoint.o -o $@

$(B)/mock-compositor: tests/mock-compositor.c $(B)/$(PROTOCOL)-server-protocol.h $(B)/$(PROTOCOL)-protocol.c
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARNINGS) $(LDFLAGS) -I$(B) $(SERVER_CFLAGS) tests/mock-compositor.c \
		$(B)/$(PROTOCOL)-protocol.c $(SERVER_LIBS) -o $@

check-policy: $(B)/test_policy
	$(B)/test_policy

# The service against a mocked iio-sensor-proxy and a mock compositor. Needs
# python3-dbusmock, dbus-daemon and wayland-server; no root, no sensor, no
# screen. Takes about a minute: the fades run in real time.
check-service: $(B)/$(NAME) $(B)/mock-compositor
	python3 tests/test_service.py $(B)

check: check-policy check-service

install: all
	install -Dm755 $(B)/$(NAME) $(DESTDIR)$(BINDIR)/$(NAME)
	install -Dm644 $(B)/$(NAME).service $(DESTDIR)$(USERUNITDIR)/$(NAME).service
	install -Dm644 data/80-$(NAME).preset $(DESTDIR)$(USERPRESETDIR)/80-$(NAME).preset

dist:
	rm -rf $(NAME)-$(VERSION)
	mkdir $(NAME)-$(VERSION)
	cp -a $(DIST_FILES) $(NAME)-$(VERSION)/
	find $(NAME)-$(VERSION) -name __pycache__ -prune -exec rm -rf {} +
	tar --owner=0 --group=0 -czf $(NAME)-$(VERSION).tar.gz $(NAME)-$(VERSION)
	rm -rf $(NAME)-$(VERSION)

clean:
	rm -rf $(B) $(NAME)-*.tar.gz

.PHONY: all install check check-policy check-service dist clean
