# This Makefile is a proxy for the Justfile: `make <target>` runs `just <target>`.

.PHONY: default
default:
	@just --list

# make doesn't try to rebuild this file through the rule below
Makefile: ;

# FORCE: also for targets named like a file or folder of the repository (docs)
.PHONY: FORCE
FORCE:

%: FORCE
	@just $@
