# SPDX-License-Identifier: GPL-3.0-or-later

NAME    = dde-fprintd-bridge
VERSION = $(shell sed -n 's/^VERSION = "\(.*\)"/\1/p' $(NAME))

PREFIX      ?= /usr
LIBEXECDIR  ?= $(PREFIX)/libexec
DATADIR     ?= $(PREFIX)/share
UNITDIR     ?= $(PREFIX)/lib/systemd/system
DESTDIR     ?=

DIST_FILES = $(NAME) Makefile README.md LICENSE $(NAME).spec data tests

all: data/$(NAME).service

data/$(NAME).service: data/$(NAME).service.in
	sed 's|@libexecdir@|$(LIBEXECDIR)|' $< > $@

install: all
	install -Dm755 $(NAME) $(DESTDIR)$(LIBEXECDIR)/$(NAME)
	install -Dm644 data/$(NAME).service $(DESTDIR)$(UNITDIR)/$(NAME).service
	install -Dm644 data/org.deepin.dde.Authenticate1.service \
		$(DESTDIR)$(DATADIR)/dbus-1/system-services/org.deepin.dde.Authenticate1.service
	install -Dm644 data/org.deepin.dde.Authenticate1.conf \
		$(DESTDIR)$(DATADIR)/dbus-1/system.d/org.deepin.dde.Authenticate1.conf

# Needs python3-dbusmock, python3-gobject and dbus-daemon; no root, no
# fingerprint reader.  The tests that involve a second user only run as root.
check:
	python3 tests/test_bridge.py

dist:
	rm -rf $(NAME)-$(VERSION)
	mkdir $(NAME)-$(VERSION)
	cp -a $(DIST_FILES) $(NAME)-$(VERSION)/
	rm -f $(NAME)-$(VERSION)/data/$(NAME).service
	find $(NAME)-$(VERSION) -name __pycache__ -prune -exec rm -rf {} +
	tar --owner=0 --group=0 -czf $(NAME)-$(VERSION).tar.gz $(NAME)-$(VERSION)
	rm -rf $(NAME)-$(VERSION)

clean:
	rm -f data/$(NAME).service $(NAME)-*.tar.gz

.PHONY: all install check dist clean
