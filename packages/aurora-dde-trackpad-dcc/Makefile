# SPDX-License-Identifier: GPL-3.0-or-later
# Only makes the source tarball; the build itself is CMake.

NAME    = aurora-dde-trackpad-dcc
VERSION = $(shell sed -n 's/^project($(NAME) VERSION \([0-9.]*\).*/\1/p' CMakeLists.txt)

DIST_FILES = CMakeLists.txt Makefile README.md LICENSE $(NAME).spec src qml misc translations tests

dist:
	rm -rf $(NAME)-$(VERSION)
	mkdir $(NAME)-$(VERSION)
	cp -a $(DIST_FILES) $(NAME)-$(VERSION)/
	find $(NAME)-$(VERSION) -name __pycache__ -prune -exec rm -rf {} +
	tar --owner=0 --group=0 -czf $(NAME)-$(VERSION).tar.gz $(NAME)-$(VERSION)
	rm -rf $(NAME)-$(VERSION)

.PHONY: dist
